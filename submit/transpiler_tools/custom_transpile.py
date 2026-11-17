
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Dec 18 17:08:55 2023

@author: live_ke
"""
import sys

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.dagcircuit import DAGCircuit
from qiskit.transpiler import PassManager, InstructionDurations
from qiskit.transpiler.basepasses import TransformationPass
from qiskit.circuit.library import (IGate, XGate, YGate, ZGate, CXGate, ECRGate, CZGate)
from qiskit.quantum_info import Operator
from itertools import combinations
from qiskit.transpiler.passes import ALAPScheduleAnalysis, PadDynamicalDecoupling, \
                                     GatesInBasis, Optimize1qGatesSimpleCommutation, Optimize1qGatesDecomposition
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager


#TODO: make sure there are self consistent tags. For example with mitigation_layout_error, check that
#      the kwargs can be the circuit tags
# change generate_transpiler to deal with receiving settings

"""########################### Transpiler ##################################"""
def generate_pauli_twirling_sets( two_qubit_gate ):
    """Generate the Pauli twirling sets for a given 2Q gate
    
    Sets are ordered such that gate[0] and gate[1] are pre-roations
    applied to control and target, respectively.  gate[2] and gate[3]
    are post-rotations for control and target, respectively.
    
    Parameters:
        two_qubit_gate (Gate): Input two-qubit gate
        
    Returns:
        list: List of all twirling gate sets
    """
    # Single qubit Pauli gates
    I = IGate()
    Z = ZGate()
    X = XGate()
    Y = YGate()
    
    # Generate 16 element list of Pauli gates, each repeated 4 times
    operator_list = [I, Z, X, Y]*4
    # This is the target unitary to which our twirled circuit should match
    target_unitary = Operator(two_qubit_gate.to_matrix())
    twirling_sets = []
    
    # For every combination in 16 choose 4 make a circuit and look for equivilence
    for gates in combinations(operator_list, 4):
        # Build a circuit for our twirled 2Q gate
        qc = QuantumCircuit(2)
        qc.append(gates[0], [0])
        qc.append(gates[1], [1])
        qc.append(two_qubit_gate, [0, 1])
        qc.append(gates[2], [0])
        qc.append(gates[3], [1])
        
        norm = np.linalg.norm(Operator.from_circuit(qc)-target_unitary)
        
        phase = None
        # If unitaries match we have a phase of zero
        if abs(norm) < 1e-15:
            phase = 0
        # If unitaries differ by a phase of pi, shift by pi
        elif abs(norm-4) < 1e-15:
            phase = np.pi

        if phase is not None:
            qc.global_phase += phase
            # Verify that our twirled circuit is a valid replacement
            assert Operator.from_circuit(qc) == target_unitary
            twirl_set = (gates, phase)
            # Check that set does not already exist
            if twirl_set not in twirling_sets:
                twirling_sets.append(twirl_set)
            
    return twirling_sets

class PauliTwirling( TransformationPass ):
    """Pauli twirl an input circuit.
    """
    def __init__(self, twirling_gate, seed=None, zne_level=1):
        """
        Parameters:
            twirling_gate (str): Which gate to twirl
            seed (int): Seed for RNG, should be < 2e32
        """
        super().__init__()
        self.twirling_groups = {} 
        
        self.twirl_set = generate_pauli_twirling_sets(CXGate())
        self.twirling_groups[CXGate().name] = self.twirl_set
        self.twirl_set = generate_pauli_twirling_sets(ECRGate())
        self.twirling_groups[ECRGate().name] = self.twirl_set
        self.twirl_set = generate_pauli_twirling_sets(CZGate())
        self.twirling_groups[CZGate().name] = self.twirl_set
        
        # This is the target gate to twirl
        self.twirling_gate = twirling_gate
        # Get the twirling set from the dict we generated above
        # This should be repalced by a cached version in practice
        self.twirling_set = self.twirling_groups[self.twirling_gate]
        # Length of the twirling set to bound RNG generation
        self.twirling_len = len(self.twirling_set)
        # Seed the NumPy RNG
        self.rng = np.random.default_rng(seed)
        
        if zne_level in [1,3,5,7,9,12]:
            self.zne_level = zne_level
        else:
            print("!!!!!!!!!!!!!\n\t\tReseting zne_level to , because "+zne_level+" was given\n!!!!!!!!!!!!!!!")
            self.zne_leve = zne_level

    def run(self, dag):
        """Insert Pauli twirls into input DAG
        
        Parameters:
            dag (DAGCircuit): Input DAG
        
        Returns:
            dag: DAG with twirls added in-place
        """
        for run in dag.collect_runs([self.twirling_gate]):
            for node in run:
                
                # Make a small DAG for the twirled circuit we are going to insert
                twirl_dag = DAGCircuit()
                # Add a register of qubits (here always 2Q)
                qreg = QuantumRegister(2)
                twirl_dag.add_qreg(qreg)
                
                # inject the zne_level, repeating the two qubit operation redundantly
                for repeat in range(self.zne_level):
                    # Generate a random int to specify the twirling gates
                    twirl_idx = self.rng.integers(0, self.twirling_len)
                    # Get the randomly selected twirling set
                    twirl_gates = self.twirling_set[twirl_idx][0]
                    twirl_phase = self.twirling_set[twirl_idx][1]
                    # gate[0] pre-applied to control
                    twirl_dag.apply_operation_back(twirl_gates[0], [qreg[0]])
                    # gate[1] pre-applied to target
                    twirl_dag.apply_operation_back(twirl_gates[1], [qreg[1]])
                    # Insert original gate
                    twirl_dag.apply_operation_back(node.op, [qreg[0], qreg[1]])
                    # gate[2] pre-applied to control
                    twirl_dag.apply_operation_back(twirl_gates[2], [qreg[0]])
                    # gate[3] pre-applied to target
                    twirl_dag.apply_operation_back(twirl_gates[3], [qreg[1]])
                    # Add a global phase gate to account for possible phase difference
                    twirl_dag.global_phase += twirl_phase
                # Replace the target gate with the twirled version
                dag.substitute_node_with_dag(node, twirl_dag)
        return dag

def generate_transpiler( settings, initial_layout = None ):
    backend = settings.backend
    if( type(backend.name) == str ):
        backend_name = backend.name
    else:
        backend_name = backend.name()

    if(' simulator' not in backend_name ):
        scheduling_method = None
    else:
        scheduling_method = None
    
    pass_manager = generate_preset_pass_manager(
        settings.base_ol,
        backend = backend, 
        scheduling_method = scheduling_method, 
        initial_layout = initial_layout
    )
    
    logical_opt = PassManager( [ PauliTwirling(settings.gate_twirl) ] )
    
    if( settings.twirl ):
        pass_manager.pre_layout = logical_opt
        
    if( settings.dd and 'simulator' not in backend_name ):
        backend_durations = InstructionDurations.from_backend(settings.backend)
        dd_seq = [ XGate(), XGate() ]
        scheduling_pm = PassManager(
            [
                ALAPScheduleAnalysis(   backend_durations         ),
                PadDynamicalDecoupling( backend_durations, dd_seq ),
            ]
        )
        pass_manager.scheduling = scheduling_pm
        
    if(settings.zne and 'simulator' not in backend_name):
        tmp_dict = dict()
        for op in backend.operations:
            if( op.name != settings.gate_twirl ):
                tmp_dict[op.name] = op
        
        optimization_pm = PassManager(
            [
                Optimize1qGatesDecomposition(     backend.target.operation_names                   ),
                
                Optimize1qGatesSimpleCommutation( basis = \
                                                     [ x for x in backend.target.operation_names ], 
                                                  run_to_completion = True                         ),
                
                GatesInBasis(                     basis_gates = \
                                                     [ x for x in backend.operation_names ]        )
            ]
        )
        pass_manager.optimization = optimization_pm

    return pass_manager

"""#########################################################################"""

"""######################### Twirl, TREX, transpile ########################"""
def generate_x( N ):
    flip = ['I','X']
    string = [flip[i] for i in np.random.randint(0,high=2,size=N) ]
    return string

def trex_pass( circ_base, trex_gates, initial_layout = None ):
    circ = circ_base.copy( )
    if(initial_layout != None):
        registers = initial_layout.get_registers()
        num_qubits = 0
        for reg in registers:
            if(reg.name != 'ancilla'):
                num_qubits += reg.size
                register = reg
        Pq = generate_x(num_qubits)
        
        for qubit_index, gate in enumerate(reversed(Pq)):
            circ.append(trex_gates[gate],[register[qubit_index]])            
    else:
        num_qubits = circ_base.num_qubits
        Pq = generate_x(num_qubits)
        
        for qubit_index, gate in enumerate(reversed(Pq)):
            circ.append(trex_gates[gate],[qubit_index])
    return circ, Pq

def trex( settings, circ_base, initial_layouts = None ):
    N_circs = settings.ncirc
    trex_gates = dict()
    trex_gates['I'] = IGate()
    trex_gates['X'] = XGate()

    circs = []
    Pqs   = []
    if(initial_layouts != None):
        for i in range(N_circs):
            circ, Pq = trex_pass( 
                circ_base, 
                trex_gates, 
                initial_layout =initial_layouts[i]
            )
            Pqs.append( Pq )
            circs.append( circ )
    else:
        # In this case, the calibration circuits just need to have the same layout
        #   so long as ZNE is not on
        for i in range(N_circs):
            circ, Pq = trex_pass( 
                circ_base, 
                trex_gates
            )
            Pqs.append( Pq )
            circs.append( circ )
    return circs, Pqs

def get_transpiled_layout( trans_circ ):
    """
    Gets the actual final layout of the circuit on the physical qubits.

    Parameters
    ----------
    trans_circ : qiskit.circuit.quantumcircuit.QuantumCircuit
        Transpiled quantum circuit

    Returns
    -------
    layout : qiskit.transpiler.layout.Layout
        Final layout of virtual qubits to physical qubits

    """

    
    TranspiledLayout = trans_circ.layout
    if( TranspiledLayout.final_layout != None ):
        layout = TranspiledLayout.final_layout
    else:
        layout = TranspiledLayout.initial_layout
    return layout

def get_transpiled_registers( trans_circ ):
    layout = get_transpiled_layout( trans_circ )
    registers = layout.get_registers()
    
    regs = []
    for reg in registers:
        regs += [ reg ]
    return regs

class EMTranspiler( ):
    def __init__( self, settings ):
        self.settings = settings
    
    def mitigation_layout_error( self, mitigation_type, **kwargs):
        print(mitigation_type+' is on and the transpiler produced different qubit layouts!',flush=True)
        params = ''
        for key in kwargs.keys():
            params  += key + '= ' + str(kwargs[key]) + '\t'
        sys.exit('Transpiler produced different layouts for '+\
                 params + '!')

    def check_trex_transpiled_layouts( self, trans_circs, trans_calibration_circs, **kwargs ):
        if( len(trans_circs) != len(trans_calibration_circs) ):
            sys.exit('Unequal number of TREX circuits between real circuits and calibration')
        
        calibration_layouts = [ get_transpiled_layout( circ ) for circ in trans_calibration_circs ]
        
        for circ_i in range(len(trans_circs)):
            if( get_transpiled_layout( trans_circs[circ_i] ) != calibration_layouts[circ_i] ):
                self.mitigation_layout_error( 
                    'TREX'
                )
        
    def transpile( self, circ_base, initial_layouts = None ):
        settings = self.settings
        
        N_circs = settings.ncirc
        if( settings.trex ):
            circs, Pqs = trex(
                settings,
                circ_base, 
                initial_layouts = initial_layouts
            )
        elif( settings.twirl and not settings.trex ):
            circs = []
            for i in range(N_circs):
                circs += [ circ_base.copy() ]           
        else: # not TREX and not TWIRL
            circs = [ circ_base.copy() ]
        
        for circ in circs:
            circ.measure_active()
        
        if( initial_layouts != None ):
            all_same = True
            for i, layout in enumerate(initial_layouts):
                if(layout != initial_layouts[0]):
                    all_same = False
                    break
            
            if( not all_same ):
                if( settings.zne ):
                    self.mitigation_layout_error( 
                        'ZNE'
                    )
                        
                trans_circs = []
                for index, layout in enumerate(initial_layouts):
                    transpiler = generate_transpiler( settings, initial_layout = layout )
                    trans_circs += [ transpiler.run(circs[index]) ]
            else:
                transpiler = generate_transpiler( 
                    settings, 
                    initial_layout = initial_layouts[0]
                )
                trans_circs = transpiler.run(circs)
        else:
            transpiler = generate_transpiler( settings )
            if( settings.zne ):
                # force all the circtuits to run on the same physical qubits
                example = transpiler.run(circs[0])
                
                layout = get_transpiled_layout( example )
                registers = get_transpiled_registers( example )
                
                # add ancialla register to abstract circuit
                for register in registers:
                    if(register.name == 'ancilla'):
                        ancilla = register
                
                for circ in circs:
                    add = True
                    for reg in circ.qregs:
                        if( reg.name == 'ancilla' ):
                            add = False
                    if( add ):
                        circ.add_register( ancilla )
                
                # regenerate transpiler
                transpiler = generate_transpiler(
                    settings, 
                    initial_layout = layout
                )
            
            trans_circs = transpiler.run( circs )
            
            """ force all the circuits to run on the same physical qubits """
            #TODO: Make this cleaner, look for a solution rather than exiting with error
            
            layout0 = get_transpiled_layout( trans_circs[0] )
            for circ_i, circ in enumerate( trans_circs ):
                if( get_transpiled_layout( circ ) != layout0 ):
                    if( settings.zne ):
                        # layouts must all be identical.
                        self.mitigation_layout_error( 
                            'ZNE'
                        )
        
        if( settings.trex ):
            for circ_i, circ in enumerate( trans_circs ):
                circ.name = Pqs[circ_i]
                
        return trans_circs
    
    def setup_blank_trex( self, trans_circs, **kwargs ):
        backend = self.settings.backend
        
        layouts = []
        for circ in trans_circs:
            layouts += [ get_transpiled_layout( circ ) ]
        
        registers = get_transpiled_registers( trans_circs[0] )
        
        calibration_circ  = QuantumCircuit( registers[0], registers[1] )
        
        trans_calibration_circs = self.transpile( 
            calibration_circ, 
            backend, 
            initial_layouts = layouts 
        )
        
        final_calibration_layouts = [ get_transpiled_layout( circ ) for circ in trans_calibration_circs ]
        
        """ Check that the TREX calibration circuits have the same final_layout """
        self.check_trex_transpiled_layouts( 
            trans_circs, 
            trans_calibration_circs
        )
        
        return trans_calibration_circs, final_calibration_layouts, registers
