#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Oct 30 16:32:24 2025

@author: live_ke
"""

"""
##################  Generate 3Q Circuits ######################################
"""
import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

import sys
import os
import four_qubit as four_q

general_path = os.path.abspath(os.path.join(os.getcwd(), "../../../general"))
sys.path.insert(0, general_path)

# set this True if you want to run a fake experiment
FakeRun = False

# set this true if you want to simulate circuits
SimulatedCircuits = True

num_qubits = 4
# four qubit minimum state scan
n_samples = 8
angles = np.arange(0,2*np.pi,2*np.pi/n_samples)

#############################

state = Statevector.from_label('0000')

fidelities = np.zeros(n_samples)

circs = []
N, tau = (2,3)
U = four_q.braiding_circuit(N=N,tau=tau)
B_dag = four_q.braid_gate().inverse()
for i in range(n_samples):
    phi = angles[i]
    circ = QuantumCircuit(num_qubits)
    prep = four_q.min_prep(phi)
    circ.append(prep,[i for i in range(num_qubits)])
    circ.append(U,[i for i in range(num_qubits)])
    circ.append(B_dag,[i for i in range(num_qubits)])
    circ.append(prep.inverse(),[i for i in range(num_qubits)])
    state_f = state.evolve(circ)
    fidelities[i] = np.abs(state_f.data[0])**2
    circs += [circ]

for circ in circs:
    print("two: "+str(len([gate for gate, _, _ in circ.decompose().decompose().data if gate.num_qubits == 2])))
    print("single: "+str(len([gate for gate, _, _ in circ.decompose().decompose().data if gate.num_qubits == 1])))
    print("depth: "+str(circ.decompose().decompose().depth()))

"""
##################  Transpile 3Q Circuits #####################################
"""


import numpy as np
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.circuit.library import XGate

tools_path = os.path.abspath(os.path.join(os.getcwd(), "../"))
sys.path.insert(0, tools_path)

from qiskit.transpiler import PassManager, InstructionDurations
from transpiler_tools.settings import EMSettings
from transpiler_tools.custom_transpile import PauliTwirling
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_experiments.library import CorrelatedReadoutError
from qiskit_ibm_runtime.fake_provider import FakeTorino, FakeFez, FakeBrisbane


# count the number of operations
def time_estimate(circ,backend,shots):
    return circ.duration*backend.dt*shots


settings = EMSettings()
if FakeRun:
    settings.backend  = FakeFez() # service.least_busy(operational=True,simulator=False)

service = QiskitRuntimeService()
settings.backend = service.backend("ibm_fez") 

settings.dd = True
settings.twirl = True

if "ecr" in settings.backend.operation_names:
    settings.gate_twirl = "ecr"
elif "cz" in settings.backend.operation_names:
    settings.gate_twirl = "cz"
elif "cx" in settings.backend.operation_names:
    settings.gate_twirl = "cx"

def setUpCirc(logical_circ, settings):

    """
    !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    Pull ZNE out from Twirl
    !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    """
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
            from qiskit.transpiler.passes import ALAPScheduleAnalysis, PadDynamicalDecoupling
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
            from qiskit.transpiler.passes import GatesInBasis, Optimize1qGatesSimpleCommutation, Optimize1qGatesDecomposition
    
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
    print("layout: " + str(qubits))
    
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
        
    from qiskit.circuit import ClassicalRegister
    
    for i,circ in enumerate(job_circs):
        circ.add_register(ClassicalRegister(num_qubits))
        circ.measure(qubits,[i for i in range(num_qubits)])
        if FakeRun:
            measurements = circ.get_instructions("measure")
            qubits = np.array([circ.qregs[0].index(m.qubits[0]) for m in measurements])
            clbits = np.array([circ.cregs[0].index(m.clbits[0]) for m in measurements])
            argsort = np.argsort(clbits)
            qubits = qubits[argsort]
            clbits = clbits[argsort]

            if i==0:
                qubits_old = qubits
            else:
                assert all(qubits == qubits_old)

    
    inverses = [ ]
    from qiskit.transpiler.passes import GatesInBasis, Optimize1qGatesSimpleCommutation, Optimize1qGatesDecomposition
    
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
         
    def check_dd(circs,backend):
        timing_constraints = backend.configuration().timing_constraints
        align = timing_constraints["pulse_alignment"]
        #min_ = timing_constraints["min_length"]
        for circ in circs:
            delays = circ.get_instructions("delay")
            durations = np.array([delay.duration for delay in delays])
            
            assert all(durations % align  == 0)
            #assert all(durations % min_  == 0)
    
    if settings.dd:
        check_dd(job_circs,settings.backend)
    
    exp = CorrelatedReadoutError(qubits)
    
    from qiskit import transpile
    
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

sessionCircs = [setUpCirc(circ,settings) for circ in circs]

"""
##################  Processing the results ##########################################
"""

from scipy.optimize import curve_fit

def exp(l,a0,a1):
    return a0*np.exp(l*a1)

ls = [1,3,5]

def get_e(p0,q):
    if type(p0)== np.ndarray:
        return np.array([get_e(p00,q) for p00 in p0])
    q2 = 2**q
    if p0>1/q2:
        return ( 1 - np.sqrt( p0 - ( (1-p0)/q2) ) )/(1+q2)
    else:
        return (1-p0)/(1+p0)

def convert_measurements(result, nq, fake=False):
    if not fake:
        meas = [i for i in result.data.values()][0].get_counts()
    else:
        meas = result
    f = np.zeros(2**nq)
    strings = [i for i in meas.keys()]
    N = np.sum([i for i in meas.values()]).item()
    for out in strings:
        f[int(out,base=2)] = meas[out]/N
    return f


def lin(l,a,b):
    return a*l + b

from uncertainties import ufloat, unumpy

def getVal(job_result, nq, num_shots, fake = False):
    if fake:
        job_result = job_result.get_counts()
        measurements = [
            res for res in job_result[6*settings.ncirc:]
        ]
    else:
        measurements = [
            [i for i in res.data.values()][0].get_counts() for res in job_result[6*settings.ncirc:]
        ]
    
    A = np.zeros((2**nq,2**nq))
    for inp, meas in enumerate(measurements):
        strings = [i for i in meas.keys()]
        for out in strings:
            A[inp,int(out,base=2)] = meas[out]/num_shots
    Ainv = np.linalg.inv(A)
    
    ncirc = settings.ncirc
    
    
    eddt1 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[:ncirc]])
    eddt3 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[1*ncirc:2*ncirc]])
    eddt5 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[2*ncirc:3*ncirc]])
    
    einvddt1 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[3*ncirc:4*ncirc]])
    einvddt3 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[4*ncirc:5*ncirc]])
    einvddt5 = np.array([np.matmul(Ainv,convert_measurements(res,nq, fake=fake))[0].item() for res in job_result[5*ncirc:6*ncirc]])
    
    
    e1vals = [i for i in get_e(einvddt1,nq)]; e1vals_mask = np.array(e1vals)<1
    evals = np.array([v for i,v in enumerate(e1vals) if e1vals_mask[i] == True] + [i for i in get_e(einvddt3,nq)] + [i for i in get_e(einvddt5,nq)])
    es = np.array([v for i,v in enumerate(eddt1) if e1vals_mask[i] == True] + [i for i in eddt3] + [i for i in eddt5])
    
    mask = evals < 0.5
    
    popt, pcov = curve_fit(
        lin, 
        evals[mask],
        es[mask]
    )
    
    zv = lin(ufloat(0,0),ufloat(popt[0],np.sqrt(pcov[0,0])), ufloat(popt[1],np.sqrt(pcov[1,1])))
    zu = zv.std_dev
    zv = zv.nominal_value
    return [eddt1,eddt3,eddt5], [einvddt1,einvddt3,einvddt5], [popt,pcov], [zv,zu]


""" 
###################################### If you want to simulate the circuits ###########################
"""
if SimulatedCircuits:
    from qiskit_aer import AerSimulator
    import json
    from qiskit_ibm_runtime import RuntimeEncoder, RuntimeDecoder

    settings.backend  = FakeFez()

    sim = AerSimulator.from_backend(settings.backend)
    num_shots = int(1.6e3)
    jobs = [sim.run(circBundle, shots=num_shots) for circBundle in sessionCircs]

    for n,job in enumerate(jobs):
        with open(f"../data/fake_job_result{n}.json", "w") as f:
            json.dump(job.result(), f, cls=RuntimeEncoder)

    vals = []
    errs = []
    for job in jobs:
        [eddt1,eddt3,eddt5], [einvddt1,einvddt3,einvddt5], [popt,pcov], [zv,zu] = getVal(job.result(),num_qubits, num_shots, fake=True)
        vals += [zv]
        errs += [zu]

    plt.scatter(angles/np.pi,fidelities, marker='o', color="green",label=r'Theory')
    plt.errorbar(angles/np.pi,vals,yerr = errs,color="blue",marker="o", label = "Experiment")
    plt.plot(np.arange(-10,10,0.01), np.ones(len(np.arange(-10,10,0.01))),linestyle="dashed",color="gray")
    plt.xlim([-0.1,2])
    #plt.ylim([0.99,1.05])
    plt.legend()
    plt.xlabel(r"$\phi$ [$\pi$]",fontsize=16)
    plt.ylabel(r"$F_{V_0}^{min}(B,U)$",fontsize=16)
    plt.title(r"3 Qubits, $N=3$, $\tau=2$, "+settings.backend.name+", i-ZNE",fontsize=16)
    plt.savefig(f"../plots/simulation6.pdf", format='pdf', bbox_inches='tight')


"""
##################  Submit 3Q Circuits ########################################
"""
num_shots = int(1.6e3)

sample_options = {
    "default_shots": num_shots,
    "environment": {
        "job_tags": ["Nq4-tau3N2-invertZNE-DD-Twirl16-CorrReadout-prep"],
        "log_level": "INFO"
    }
}

sampler = Sampler(mode=settings.backend,options=sample_options)


jobs = []
for job_circ in sessionCircs:
    job = sampler.run(job_circ)
    jobs.append(job)

job_ids = np.asarray([job.job_id() for job in jobs])
np.save("../data/job_ids",job_ids)



"""
#################### Give session ID here for full scan plot ##################
"""

# session_id = Stored in line 394 or pulled from the online portal

#jobs = service.jobs(session_id = session_id, limit = None)

'''
vals = []
errs = []
for job in jobs:
    [eddt1,eddt3,eddt5], [einvddt1,einvddt3,einvddt5], [popt,pcov], [zv,zu] = getVal(job.result(),num_qubits, num_shots)
    vals += [zv]
    errs += [zu]

plt.scatter(angles/np.pi,fidelities, marker='o', color="green",label=r'Theory')
plt.errorbar(angles/np.pi,vals,yerr = errs,color="blue",marker="o", label = "Experiment")
plt.plot(np.arange(-10,10,0.01), np.ones(len(np.arange(-10,10,0.01))),linestyle="dashed",color="gray")
plt.xlim([-0.1,2])
#plt.ylim([0.99,1.05])
plt.legend()
plt.xlabel(r"$\phi$ [$\pi$]",fontsize=16)
plt.ylabel(r"$F_{V_0}^{min}(B,U)$",fontsize=16)
plt.title(r"3 Qubits, $N=3$, $\tau=2$, "+settings.backend.name+", i-ZNE",fontsize=16)
plt.savefig("plots/q3-iZNE-"+settings.backend.name+"-scan_new.png")
plt.savefig("plots/q3-iZNE-"+settings.backend.name+"-scan_new.pdf")

np.save("data/angles_new",angles/np.pi)
np.save("data/fidelities_theory_new",fidelities)
np.save("data/fidelities_experimen_newt",vals)
np.save("data/fidelities_experiment_err_new",errs)


"""
#################### Single data point extrapolation plot #####################
"""

[eddt1,eddt3,eddt5], [einvddt1,einvddt3,einvddt5], [popt,pcov], [zv,zu] = getVal(jobs[0].result(),num_qubits, num_shots)


plt.clf()
plt.scatter(get_e(einvddt1,4),eddt1,color="blue",marker="o")
plt.scatter(get_e(einvddt3,4),eddt3,color="orange",marker="x")
plt.scatter(get_e(einvddt5,4),eddt5,color="green",marker="v")
plt.plot(np.arange(0,0.06,0.001),lin(np.arange(0,0.06,0.001),popt[0],popt[1]),color="black",linestyle="--")
plt.plot(np.arange(0,0.06,0.001),fidelities[0]*np.ones(len(np.arange(0,0.06,0.001))),color="black",linestyle="--",alpha=0.5)
plt.errorbar([0],[zv],yerr =zu, marker="X",color="black")
plt.scatter([0],[zv],marker="X",s=150,color="black")
plt.legend(["ECR 1", "ECR 3", "ECR 5", "iZNE Fit", "Exact", "Extrapolation"])
plt.xlabel(r"error strength $\epsilon$",fontsize=16)
plt.ylabel(r"$F_{V_0}^{min}(B,U)$",fontsize=16)
plt.title(r"$\phi=0$, 3 Qubits, $N=3$, $\tau=2$, "+settings.backend.name+", i-ZNE",fontsize=16)
#plt.xlim([-0.0005,0.045])
#plt.ylim([0.225,1.2])
plt.savefig("plots/q3-iZNE-"+settings.backend.name+"-readout_new.png")
plt.savefig("plots/q3-iZNE-"+settings.backend.name+"-readout_new.pdf")


np.save("data/error_axis_ecr1_new",get_e(einvddt1,4))
np.save("data/error_axis_ecr3_new",get_e(einvddt3,4))
np.save("data/error_axis_ecr5_new",get_e(einvddt5,4))
np.save("data/fidelity_ecr1_new",eddt1)
np.save("data/fidelity_ecr3_new",eddt3)
np.save("data/fidelity_ecr5_new",eddt5)
np.save("data/zero_extrapolation_new",np.asarray([zv]))
np.save("data/zero_extrapolation_err_new",np.asarray([zu]))
'''










