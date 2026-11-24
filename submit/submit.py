
# Standard library imports
import os
import sys
import json

# Third-party imports
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import ClassicalRegister
from qiskit.circuit.library import XGate
from qiskit.transpiler import PassManager, InstructionDurations
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit.transpiler.passes import (
    ALAPScheduleAnalysis,
    PadDynamicalDecoupling,
    GatesInBasis,
    Optimize1qGatesSimpleCommutation,
    Optimize1qGatesDecomposition,
)

from qiskit_ibm_runtime import RuntimeEncoder, RuntimeDecoder
from qiskit_experiments.library import CorrelatedReadoutError

tools_path = os.path.abspath(os.path.join(os.getcwd(), "./"))
sys.path.insert(0, tools_path)
from transpiler_tools.settings import EMSettings
from transpiler_tools.custom_transpile import PauliTwirling

#############################################################################
########################    CONFIGURATION    ################################
#############################################################################

# set number of qubits
num_qubits = 4

# set number of shots and number of angles for the fidelity scan
num_shots = int(1.6e3)
n_samples = 8
angles = np.arange(0, 2*np.pi, 2*np.pi/n_samples)

# Option
FakeRun = True  # Set to False for real IBM Quantum execution

settings = EMSettings()

settings.dd = True
settings.twirl = True

#############################################################################
#############################################################################
#############################################################################

print(" > CONFIGURATION")
print(f" >> qubit number: {num_qubits}")
print(f" >> shot number: {num_shots}")
print(f" >> sample number: {n_samples}")
print(f" >> fake backend: {FakeRun}")
print(f" >> dynamical decoupling: {settings.dd}")
print(f" >> pauli twirling: {settings.twirl}")

print(" > [1/2] generate circuits")

# Conditional imports (only needed for specific backend)
if FakeRun:
    from qiskit_aer import AerSimulator
    from qiskit_ibm_runtime.fake_provider import FakeFez
    settings.backend = FakeFez()
else:
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
    service = QiskitRuntimeService()
    settings.backend = service.backend("ibm_fez")
circuit_path = os.path.abspath(os.path.join(os.getcwd(), "../circuits"))
sys.path.insert(0, circuit_path)
# Conditional imports (only needed for specific qubit number)
if num_qubits == 3:
    import three_qubit as q_circuits
if num_qubits == 4:
    import four_qubit as q_circuits

circs = []
N, tau = (2, 3)
U = q_circuits.braiding_circuit(N=N, tau=tau)
B_dag = q_circuits.braid_gate().inverse()
for i in range(n_samples):
    phi = angles[i]
    circ = QuantumCircuit(num_qubits)
    prep = q_circuits.min_prep(phi)
    circ.append(prep, [i for i in range(num_qubits)])
    circ.append(U, [i for i in range(num_qubits)])
    circ.append(B_dag, [i for i in range(num_qubits)])
    circ.append(prep.inverse(), [i for i in range(num_qubits)])
    circs += [circ]

def time_estimate(circ, backend, shots):
    return circ.duration * backend.dt * shots

if "ecr" in settings.backend.operation_names:
    settings.gate_twirl = "ecr"
elif "cz" in settings.backend.operation_names:
    settings.gate_twirl = "cz"
elif "cx" in settings.backend.operation_names:
    settings.gate_twirl = "cx"

def setUpCirc(logical_circ, settings):
    def em_transpile(settings,zne_level=1,initial_layout=[None]):
        pass_manager = generate_preset_pass_manager(
            settings.base_ol,
            backend = settings.backend
        )
        if initial_layout[0] != None:
            pass_manager.layout = generate_preset_pass_manager(
                settings.base_ol,
                backend = settings.backend,
                initial_layout = initial_layout
            ).layout
            pass_manager.routing = generate_preset_pass_manager(
                settings.base_ol,
                backend = settings.backend,
                initial_layout = initial_layout
            ).routing
        if( settings.dd ):
            backend_durations = InstructionDurations.from_backend(settings.backend)
            dd_seq = [ XGate(), XGate() ]
            scheduling_pm = PassManager(
                [
                    ALAPScheduleAnalysis(   
                        backend_durations         
                    ),
                    PadDynamicalDecoupling(
                        backend_durations,
                        dd_seq,
                        target=settings.backend.target
                    ),
                ]
            )
            pass_manager.scheduling += scheduling_pm
        if( settings.twirl ):
            pass_manager.post_optimization = PassManager( [ PauliTwirling(settings.gate_twirl, zne_level=zne_level) ] )
            pass_manager.post_optimization += generate_preset_pass_manager(
                settings.base_ol,
                backend = settings.backend
            ).translation
            pass_manager.post_optimization += PassManager(
                [
                    Optimize1qGatesDecomposition(     settings.backend.target.operation_names                   ),
                    
                    Optimize1qGatesSimpleCommutation( basis = \
                                                         [ x for x in settings.backend.target.operation_names ], 
                                                      run_to_completion = True                         ),
                    
                    GatesInBasis(                     basis_gates = \
                                                         [ x for x in settings.backend.operation_names ]        )
                ]
            )
        return pass_manager
    
    tmp = logical_circ.copy()
    tmp.measure_active()
    tcirc = generate_preset_pass_manager(
        settings.base_ol,
        backend = settings.backend
    ).run(tmp)
    
    measurements = tcirc.get_instructions("measure")
    qubits = np.array([tcirc.qregs[0].index(m.qubits[0]) for m in measurements])
    clbits = np.array([tcirc.cregs[0].index(m.clbits[0]) for m in measurements])
    argsort = np.argsort(clbits)
    qubits = qubits[argsort]
    print(" >> layout: "+str(qubits))
    
    em1 = em_transpile(settings,zne_level=1, initial_layout=qubits)
    em3 = em_transpile(settings,zne_level=3, initial_layout=qubits)
    em5 = em_transpile(settings,zne_level=5, initial_layout=qubits)
    
    job_circs = [
        em1.run(logical_circ) for i in range(16)
    ] + [
        em3.run(logical_circ) for i in range(16)
    ] + [
        em5.run(logical_circ) for i in range(16)
    ]
        
    for i, circ in enumerate(job_circs):
        circ.add_register(ClassicalRegister(num_qubits))
        circ.measure(qubits, [i for i in range(num_qubits)])
    
    inverses = []
    
    for circ in job_circs:
        tmp = circ.copy()
        tmp.remove_final_measurements()
        tmpinv = tmp.inverse()
        tmpinv = generate_preset_pass_manager(
            settings.base_ol,
            backend = settings.backend
        ).translation.run(tmpinv)
        tmpinv = PassManager(
            [
                Optimize1qGatesDecomposition(     settings.backend.target.operation_names                   ),
                
                Optimize1qGatesSimpleCommutation( basis = \
                                                     [ x for x in settings.backend.target.operation_names ], 
                                                  run_to_completion = True                         ),
                
                GatesInBasis(                     basis_gates = \
                                                     [ x for x in settings.backend.operation_names ]        )
            ]
        ).run(tmpinv)
        tmp = tmp.compose(tmpinv)
        tmp.add_register(ClassicalRegister(num_qubits))
        tmp.measure(qubits,[i for i in range(num_qubits)])
        inverses += [tmp]
        
        
    job_circs += inverses
    
    for i in range(16):
        job_circs[i       ].name = "DD-Twirl_"+str(i)+"-ZNE_1"
        job_circs[16 +   i].name = "DD-Twirl_"+str(i)+"-ZNE_3"
        job_circs[2*16 + i].name = "DD-Twirl_"+str(i)+"-ZNE_5"
        job_circs[3*16 + i].name = "DD-Twirl_"+str(i)+"-ZNE_1_inverse"
        job_circs[4*16 + i].name = "DD-Twirl_"+str(i)+"-ZNE_3_inverse"
        job_circs[5*16 + i].name = "DD-Twirl_"+str(i)+"-ZNE_5_inverse"
         
    def check_dd(circs, backend):
        timing_constraints = backend.configuration().timing_constraints
        align = timing_constraints["pulse_alignment"]
        for circ in circs:
            delays = circ.get_instructions("delay")
            durations = np.array([delay.duration for delay in delays])
            assert all(durations % align == 0)

    if settings.dd:
        check_dd(job_circs, settings.backend)

    exp = CorrelatedReadoutError(qubits)
    
    calib = []
    for i, c1 in enumerate(exp.circuits()):
        c1 = transpile(c1,backend=settings.backend,initial_layout=qubits)
        c1.remove_final_measurements()
        c1.add_register(ClassicalRegister(num_qubits))
        c1.measure(qubits,clbits)
        c1.name = "Corr-Readout-"+str(i)
        calib += [c1]
    
    job_circs += calib
    return job_circs

sessionCircs = [setUpCirc(circ, settings) for circ in circs]

# Execute jobs
print(" > [2/2] execute jobs")

if FakeRun:
    # Use AerSimulator with Fake Backend
    sim = AerSimulator.from_backend(settings.backend)
    jobs = [sim.run(circBundle, shots=num_shots) for circBundle in sessionCircs]
    
    # Save fake job results for later processing
    results = []
    for n, job in enumerate(jobs):
        res = job.result()
        with open(f"../data/fake_job_result{n}.json", "w") as f:
            json.dump(res, f, cls=RuntimeEncoder)
        results += [res]
        print(f" >> job {n} - Done ")
    evaluate_path = os.path.abspath(os.path.join(os.getcwd(), "../evaluate/experiments"))
    sys.path.insert(0, evaluate_path)
    import evaluate_experiment as eval
    print(" >> evaluate")
    eval.create_plots(num_qubits=num_qubits, results=results, angles=angles, fake=True)
else:
    # Use real IBM Quantum backend via Sampler
    sample_options = {
        "default_shots": num_shots,
        "environment": {
            "job_tags": ["Nq4-tau3N2-invertZNE-DD-Twirl16-CorrReadout-prep"],
            "log_level": "INFO"
        }
    }
    sampler = Sampler(mode=settings.backend, options=sample_options)
    jobs = [sampler.run(job_circ) for job_circ in sessionCircs]
    
    # Save job IDs for real backend jobs. You have to download the job results after execution from the IBM Quantum Platform
    job_ids = np.asarray([job.job_id() for job in jobs])
    np.save("../data/job_ids", job_ids)

print(" > finished.")