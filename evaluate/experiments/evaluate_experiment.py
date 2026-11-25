
import sys
import os
import json

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
import numpy as np
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
from uncertainties import ufloat, unumpy, umath

from qiskit_ibm_runtime import QiskitRuntimeService, RuntimeEncoder, RuntimeDecoder

import numpy as np
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
import matplotlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "../../data")
CIRC_DIR = os.path.join(BASE_DIR, "../../circuits")
OUT_DIR = os.path.join(BASE_DIR, "../../plots") 
os.makedirs(OUT_DIR, exist_ok=True)

style_path = os.path.join(BASE_DIR, "paper.mplstyle")
plt.style.use(style_path)

num_pt = 16

#######################################################################################

def get_theory(angles,num_qubits):
    sys.path.insert(0, CIRC_DIR)
    if num_qubits == 3:
        import three_qubit as q_circuits
    if num_qubits == 4:
        import four_qubit as q_circuits

    num_samples = len(angles)
    fidelities = np.zeros(num_samples)
    if num_qubits == 3:
        state = Statevector.from_label('000')
    if num_qubits == 4:
        state = Statevector.from_label('0000')
    N, tau = (2,3)
    U = q_circuits.braiding_circuit(N=N,tau=tau)
    B_dag = q_circuits.braid_gate().inverse()
    for i in range(num_samples):
        phi = angles[i]
        circ = QuantumCircuit(num_qubits)
        prep = q_circuits.min_prep(phi)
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
        #job_result = job_result.get_counts()
        measurements = [
            res for res in job_result[6*num_pt:]
        ]
    else:
        measurements = [
            [i for i in res.data.values()][0].get_counts() for res in job_result[6*num_pt:]
        ]
    return measurements

#######################################################################################

def convert_measurements(job_result, num_qubits, fake=False):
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

def get_e(p0, num_qubits):
    if type(p0) == np.ndarray:
        return np.array([get_e(p00, num_qubits) for p00 in p0])
    q2 = 2**num_qubits
    if p0>1/q2:
        return ( 1 - np.sqrt( p0 - ( (1-p0)/q2) ) )/(1+q2)
    else:
        return (1-p0)/(1+p0)

#######################################################################################

def get_A(job_result, num_qubits ,num_shots,fake=False):
    A = np.zeros((2**num_qubits,2**num_qubits))
    measurements = get_measurements(job_result=job_result,fake=fake)
    for inp, meas in enumerate(measurements):
        strings = [i for i in meas.keys()]
        for out in strings:
            A[inp,int(out,base=2)] = meas[out]/num_shots
    Ainv = np.linalg.inv(A)
    return A,Ainv

#######################################################################################

def getVal(job_result, num_qubits, num_shots, fake = False):

    A,Ainv = get_A(job_result=job_result, num_qubits=num_qubits,num_shots=num_shots,fake=fake)
    
    eddt1 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[:num_pt]])
    eddt3 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[1*num_pt:2*num_pt]])
    eddt5 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[2*num_pt:3*num_pt]])
    
    einvddt1 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[3*num_pt:4*num_pt]])
    einvddt3 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[4*num_pt:5*num_pt]])
    einvddt5 = np.array([np.matmul(Ainv,convert_measurements(res, num_qubits, fake=fake))[0].item() for res in job_result[5*num_pt:6*num_pt]])
    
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

def icZNE(eddts, einvddts, num_qubits):
    eddt1,eddt3,eddt5 = eddts
    einvddt1,einvddt3,einvddt5 = einvddts

    def lin(l,a,b):
        return a*l + b
    
    e1vals = [i for i in get_e(einvddt1, num_qubits)]; e1vals_mask = np.array(e1vals)<1
    evals = np.array([v for i,v in enumerate(e1vals) if e1vals_mask[i] == True] + [i for i in get_e(einvddt3, num_qubits)] + [i for i in get_e(einvddt5, num_qubits)])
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

def job_analysis(job_result, num_qubits, num_shots, fake = False):
    eddts, einvddts = getVal(job_result, num_qubits, num_shots, fake = fake)
    param_s,zv_s = sZNE(eddts)
    param_ic,zv_ic = icZNE(eddts, einvddts, num_qubits)
    errs = [[get_e(i, num_qubits) for i in einvddts[0]]] + [[get_e(i, num_qubits) for i in einvddts[1]]] + [[get_e(i, num_qubits) for i in einvddts[2]]]
    return {'errs': errs,
           'fids': eddts,
           'standardZNE': [param_s,zv_s],
           'icZNE': [param_ic,zv_ic]}


#######################################################################################

def weighted_mean(vals,errs):
    weights = 1/np.array(errs)**2
    mean = np.average(vals, weights=weights)
    sigma_int = np.sqrt(1 / np.sum(weights))
    sigma_ext = np.sqrt( np.average( (np.array(vals)-mean)**2, weights=weights) / (len(vals)-1) )
    sigma = max(sigma_int,sigma_ext)
    return ufloat(mean,sigma)

def uexp(l,a0,a1):
    return a0*umath.exp(l*a1)

def exp(l,a0,a1):
    return a0*np.exp(l*a1)

def lin(l,a,b):
    return a*l + b

#######################################################################################

def create_plots(num_qubits, results=None, angles=None, fake=False):

    if fake:
        fake_string = "fake-"
    else:
        fake_string = ""

    if results == None:
        if num_qubits == 3:
            with open(os.path.join(DATA_DIR,"3Q_experiment_info.json"), "r") as f:
                info = json.load(f, cls=RuntimeDecoder)
            with open(os.path.join(DATA_DIR,"3Q_experiment_results.json"), "r") as f:
                results = json.load(f, cls=RuntimeDecoder)

        if num_qubits == 4:
            with open(os.path.join(DATA_DIR,"4Q_experiment_info.json"), "r") as f:
                info = json.load(f, cls=RuntimeDecoder)
            with open(os.path.join(DATA_DIR,"4Q_experiment_results.json"), "r") as f:
                results = json.load(f, cls=RuntimeDecoder)

        angles = np.array(info['angles'])

    fidelities = get_theory(angles=angles, num_qubits=num_qubits)
    evaluations = []

    for res in results:
        if fake:
            num_shots = sum(res.get_counts(0).values())
            res = res.get_counts()
        else:
            num_shots = results[0][0].data['c0'].num_shots

        evaluations += [job_analysis(job_result=res, num_qubits=num_qubits, num_shots=num_shots, fake = fake)]

    vals = np.array([ev['icZNE'][1].nominal_value for ev in evaluations])
    errs = np.array([ev['icZNE'][1].std_dev for ev in evaluations])

    mean = weighted_mean(vals,errs)

    print(f" >>> icZNE mean = {mean}")

    fig0, ax0 = plt.subplots(figsize=(6.2, 3))
    ax0.scatter(angles/np.pi,fidelities, marker='o', color="C2", label='Theory')
    ax0.errorbar(angles/np.pi,vals, yerr = errs, color="C0", marker="o", ls='none', label = "Experiment")
    ax0.plot(np.arange(-10,10,0.01), [mean.nominal_value for i in np.arange(-10,10,0.01)], color="C0", label='Weighted Mean',linewidth=1.2)
    ax0.plot(np.arange(-10,10,0.01), [mean.nominal_value+mean.std_dev for i in np.arange(-10,10,0.01)], linestyle="dashed", color="C0", label='Uncertainty',linewidth=1.2)
    ax0.plot(np.arange(-10,10,0.01), [mean.nominal_value-mean.std_dev for i in np.arange(-10,10,0.01)], linestyle="dashed", color="C0",linewidth=1.2)
    ax0.set_xlim([-0.1,2])
    if num_qubits == 3:
        plt.ylim([0.89, 1.04])
        ax0.set_yticks([0.90,0.95,1.00])
        ax0.set_yticklabels(["0.90", "0.95", "1.00"])
    if num_qubits == 4:
        ax0.set_ylim([0.96, 1.03])
        ax0.set_yticks([0.96,0.98,1.00,1.02])
        ax0.set_yticklabels(["0.96", "0.98", "1.00", "1.02"])
    ax0.set_xticks([0,0.5,1,1.5,2])
    ax0.set_xticklabels(["0.0", "0.5", "1.0", "1.5", "2.0"])

    handles, labels = ax0.get_legend_handles_labels()
    order = [0,3,1,2]
    ax0.legend([handles[i] for i in order], [labels[i] for i in order],loc='upper left', bbox_to_anchor=(1, 0.75))

    ax0.set_xlabel(r"Angle $\phi/\pi$")
    ax0.set_ylabel(r"Gate Fidelity $F(\phi)$")

    fig0.tight_layout(pad=0.1)

    fig0.savefig(os.path.join(OUT_DIR, fake_string+str(num_qubits)+"Q-fidelity-scan.pdf"), format='pdf', bbox_inches='tight')
    plt.close(fig0)

    #######################################################################################

    for index in range(len(angles)):

        ev = evaluations[index]
        param_ic,zv_ic = ev['icZNE']
        popt = param_ic[0]
        pcov = param_ic[1]
        zv = zv_ic.nominal_value
        zu = zv_ic.std_dev

        if num_qubits == 3:
            y0 = 0.45
            y1 = 1.05
        if num_qubits == 4:
            y0 = 0.2
            y1 = 1.05

        fig1, ax1 = plt.subplots(figsize=(4.5, 3))

        x0 = -5e-3
        x1 = max(ev['errs'][2])-x0

        # Linien + Extrapolation
        ax1.plot(np.arange(x0,x1,0.001),
                lin(np.arange(x0,x1,0.001),popt[0],popt[1]),
                color="black", linestyle="--", label="ZNE Fit")
        ax1.plot(np.arange(x0,x1,0.001),
                fidelities[0]*np.ones(len(np.arange(x0,x1,0.001))),
                color="black", lw=2, ls=":", alpha=0.5, label="Exact")
        ax1.errorbar([0],[zv],yerr=zu, marker="X", color="black")
        ax1.scatter([0],[zv],marker="X",s=150,color="black",label="Extrapolation")

        # Legende für Linien/Extrapolation (z.B. unten links)
        leg1 = ax1.legend(loc="lower left")
        ax1.add_artist(leg1)

        # Scatter mit Handles speichern
        sc1 = ax1.scatter(ev['errs'][0],ev['fids'][0],color="C0",marker="o", label="1 CZ")
        sc2 = ax1.scatter(ev['errs'][1],ev['fids'][1],color="C1",marker="x", label="3 CZ")
        sc3 = ax1.scatter(ev['errs'][2],ev['fids'][2],color="C2",marker="v", label="5 CZ")



        # zweite Legende NUR für Scatter oben rechts
        ax1.legend(handles=[sc1, sc2, sc3],
                labels=["1 CZ", "3 CZ", "5 CZ"],
                loc="upper right",
                bbox_to_anchor=(1.0, 0.9) )

        ax1.set_xlabel(r"Error Strength $\epsilon$")
        ax1.set_ylabel(rf"Gate Fidelity $F({index})$")

        ax1.set_yticks([0.6,0.8,1.0])
        ax1.set_yticklabels(["0.6", "0.8", "1.0"])
        ax1.set_xticks([0.00,0.02,0.04,0.06])
        ax1.set_xticklabels(["0.00","0.02","0.04","0.06"])

        ax1.set_xlim([x0,x1])
        ax1.set_ylim([y0,y1])

        fig1.tight_layout(pad=0.1)

        fig1.savefig(os.path.join(OUT_DIR, fake_string+str(num_qubits)+"Q-icZNE-"+str(index)+".pdf"), format='pdf', bbox_inches='tight')
        plt.close(fig1)


    #######################################################################################

    for index in range(len(angles)):
        ev = evaluations[index]
        param_ic,zv_ic = ev['icZNE']
        popt = param_ic[0]
        pcov = param_ic[1]
        zv = zv_ic.nominal_value
        zu = zv_ic.std_dev

        if num_qubits == 3:
            y0 = 0.45
            y1 = 1.05
        if num_qubits == 4:
            y0 = 0.2
            y1 = 1.05

        x0 = -5e-3
        x1 = max(ev['errs'][2])-x0

        fig2, (ax2, ax3) = plt.subplots(1, 2, figsize=(7, 3))

        ax2.plot(np.arange(x0,x1,0.001),lin(np.arange(x0,x1,0.001),popt[0],popt[1]),color="black",linestyle="--", label="ZNE Fit")
        ax2.plot(np.arange(x0,x1,0.001),fidelities[0]*np.ones(len(np.arange(x0,x1,0.001))),color="black", lw=2, ls=":",alpha=0.5, label="Exact")
        ax2.errorbar([0],[zv],yerr=zu, marker="X", color="black")
        ax2.scatter([0],[zv],marker="X",s=150,color="black",label="Extrapolation")
        ax2.scatter(ev['errs'][0],ev['fids'][0],color="C0",marker="o")
        ax2.scatter(ev['errs'][1],ev['fids'][1],color="C1",marker="x")
        ax2.scatter(ev['errs'][2],ev['fids'][2],color="C2",marker="v")
        ax2.set_title("Inverted Circuit ZNE")
        ax2.legend()
        ax2.set_xlabel(r"Error Strength $\epsilon$")
        ax2.set_ylabel(rf"Gate Fidelity $F({index})$")
        ax2.set_xlim([x0,x1])
        ax2.set_ylim([y0,y1])

        param_s,zv_s = ev['standardZNE']
        popt = param_s[0]
        pcov = param_s[1]
        zv = zv_s.nominal_value
        zu = zv_s.std_dev

        print(" >>> sZNE:  "+str(zv_s))
        print(" >>> icZNE: "+str(zv_ic))

        x0 = -0.5
        x1 = 5 - x0
        ax3.scatter(np.ones(16),ev['fids'][0],color="C0",marker="o")
        ax3.scatter(3*np.ones(16),ev['fids'][1],color="C1",marker="x")
        ax3.scatter(5*np.ones(16),ev['fids'][2],color="C2",marker="v")
        ax3.plot(np.arange(x0, 5-x0,0.01),exp(np.arange(x0, 5-x0,0.01),popt[0],popt[1]),color="black",linestyle="--")
        ax3.plot(np.arange(x0, 5-x0,0.01),fidelities[0]*np.ones(len(np.arange(x0, 5-x0,0.01))),color="black", lw=2, ls=":",alpha=0.5)
        ax3.errorbar([0],[zv],yerr= zu,color="black")
        ax3.scatter([0],[exp(0,popt[0],popt[1])],marker="X",color="black",s=150)
        ax3.legend(["1 CZ", "3 CZ", "5 CZ"])
        ax3.set_xlabel(r"CZ Amplification $\lambda$")
        ax3.set_xlim([x0, x1])
        ax3.set_ylim([y0,y1])
        ax3.set_xticks([0,1,2,3,4,5])
        ax3.set_yticklabels([])
        ax3.set_title("Standard ZNE")

        fig2.tight_layout(pad=0.1,w_pad=0.7)

        fig2.savefig(os.path.join(OUT_DIR, fake_string+str(num_qubits)+"Q-ZNE-compare-"+str(index)+".pdf"), format='pdf', bbox_inches='tight')
        plt.close(fig2)
