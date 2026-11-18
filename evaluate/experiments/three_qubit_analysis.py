
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
import numpy as np
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
from uncertainties import ufloat, unumpy, umath

import sys
import os

general_path = os.path.abspath(os.path.join(os.getcwd(), "../../../general"))
sys.path.insert(0, general_path)
import three_qubit as three_q

num_pt = 16
num_qubits = 3

#######################################################################################

def get_theory(angles):
    num_samples = len(angles)
    fidelities = np.zeros(num_samples)
    state = Statevector.from_label('000')
    N, tau = (2,3)
    U = three_q.braiding_circuit(N=N,tau=tau)
    B_dag = three_q.braid_gate().inverse()
    for i in range(num_samples):
        phi = angles[i]
        circ = QuantumCircuit(num_qubits)
        prep = three_q.min_prep(phi)
        circ.append(prep,[i for i in range(num_qubits)])
        circ.append(U,[i for i in range(num_qubits)])
        circ.append(B_dag,[i for i in range(num_qubits)])
        circ.append(prep.inverse(),[i for i in range(num_qubits)])
        state_f = state.evolve(circ)
        fidelities[i] = np.abs(state_f.data[0])**2
    return fidelities

#######################################################################################

def get_measurements(job_result, fake = False):
    if fake:
        job_result = job_result.get_counts()
        measurements = [
            res for res in job_result[6*num_pt:]
        ]
    else:
        measurements = [
            [i for i in res.data.values()][0].get_counts() for res in job_result[6*num_pt:]
        ]
    return measurements

#######################################################################################

def convert_measurements(job_result, fake=False):
    if not fake:
        meas = [i for i in job_result.data.values()][0].get_counts()
    else:
        meas = job_result
    f = np.zeros(2**num_qubits)
    strings = [i for i in meas.keys()]
    N = np.sum([i for i in meas.values()]).item()
    for out in strings:
        f[int(out,base=2)] = meas[out]/N
    return f

#######################################################################################

def get_e(p0):
    if type(p0) == np.ndarray:
        return np.array([get_e(p00) for p00 in p0])
    q2 = 2**num_qubits
    if p0>1/q2:
        return ( 1 - np.sqrt( p0 - ( (1-p0)/q2) ) )/(1+q2)
    else:
        return (1-p0)/(1+p0)

#######################################################################################

def get_A(job_result,num_shots,fake=False):
    A = np.zeros((2**num_qubits,2**num_qubits))
    measurements = get_measurements(job_result=job_result,fake=fake)
    for inp, meas in enumerate(measurements):
        strings = [i for i in meas.keys()]
        for out in strings:
            A[inp,int(out,base=2)] = meas[out]/num_shots
    Ainv = np.linalg.inv(A)
    return A,Ainv

#######################################################################################

def getVal(job_result, num_shots, fake = False):
    
    A,Ainv = get_A(job_result=job_result,num_shots=num_shots,fake=fake)
    
    eddt1 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[:num_pt]])
    eddt3 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[1*num_pt:2*num_pt]])
    eddt5 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[2*num_pt:3*num_pt]])
    
    einvddt1 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[3*num_pt:4*num_pt]])
    einvddt3 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[4*num_pt:5*num_pt]])
    einvddt5 = np.array([np.matmul(Ainv,convert_measurements(res, fake=fake))[0].item() for res in job_result[5*num_pt:6*num_pt]])
    
    return [eddt1,eddt3,eddt5], [einvddt1,einvddt3,einvddt5]

#######################################################################################

def sZNE(eddts):
    
    def exp(l,a0,a1):
        return a0*np.exp(l*a1)

    lambdas = [1,3,5]
    data = [np.average(eddts[0]),np.average(eddts[1]),np.average(eddts[2])]
    popt,pcov = curve_fit(exp,lambdas,data)

    def uexp(l,a0,a1):
        return a0*umath.exp(l*a1)

    zv = uexp(ufloat(0,0),ufloat(popt[0],np.sqrt(pcov[0,0])), ufloat(popt[1],np.sqrt(pcov[1,1])))

    return [popt,pcov],zv

#######################################################################################

def icZNE(eddts, einvddts):
    eddt1,eddt3,eddt5 = eddts
    einvddt1,einvddt3,einvddt5 = einvddts

    def lin(l,a,b):
        return a*l + b
    
    e1vals = [i for i in get_e(einvddt1)]; e1vals_mask = np.array(e1vals)<1
    evals = np.array([v for i,v in enumerate(e1vals) if e1vals_mask[i] == True] + [i for i in get_e(einvddt3)] + [i for i in get_e(einvddt5)])
    es = np.array([v for i,v in enumerate(eddt1) if e1vals_mask[i] == True] + [i for i in eddt3] + [i for i in eddt5])
    
    mask = evals < 0.5
    
    popt, pcov = curve_fit(
        lin, 
        evals[mask],
        es[mask]
    )
    
    zv = lin(ufloat(0,0),ufloat(popt[0],np.sqrt(pcov[0,0])), ufloat(popt[1],np.sqrt(pcov[1,1])))
    return [popt,pcov],zv

#######################################################################################

def job_analysis(job_result, num_shots, fake = False):
    eddts, einvddts = getVal(job_result, num_shots, fake = fake)
    param_s,zv_s = sZNE(eddts)
    param_ic,zv_ic = icZNE(eddts, einvddts)
    errs = [[get_e(i) for i in einvddts[0]]] + [[get_e(i) for i in einvddts[1]]] + [[get_e(i) for i in einvddts[2]]]
    return {'errs': errs,
           'fids': eddts,
           'standardZNE': [param_s,zv_s],
           'icZNE': [param_ic,zv_ic]}
    