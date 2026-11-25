import numpy as np
import json
from qiskit.quantum_info import Operator
from joblib import Parallel, delayed

import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "../../data")
CIRC_DIR = os.path.join(BASE_DIR, "../../circuits")

sys.path.insert(0, CIRC_DIR)
import two_qubit as two_q

def scan_gate_fidelity(N,tau):
    circ = two_q.braiding_circuit(N=N,tau=tau)
    circ.append(two_q.braid_gate().inverse(),[0,1])

    op = Operator(circ)
    lambda_minus = op.data[0,0]
    lambda_plus = op.data[1,1]

    samples = 10000
    phis = np.linspace(0,np.pi/2,samples)
    fidelities = np.zeros(samples)

    for i in range(samples):
        phi = phis[i]
        fidelities[i] = np.abs( lambda_minus*np.sin(phi/2)**2 + lambda_plus*np.cos(phi/2)**2 )**2

    return (phis,fidelities)

def compute_row(t_idx, tau_values, N_values):
    tau = tau_values[t_idx]
    row = np.zeros(len(N_values))
    for n in range(len(N_values)):
        N = N_values[n]
        phis, fidelities = scan_gate_fidelity(N=N, tau=tau)
        row[n] = np.min(fidelities)
    print(f" >> {t_idx+1} out of {len(tau_values)} - Done")
    return t_idx, row

print(" > start")

###############################################################################
#############################    CONFIGURATION    #############################
###############################################################################

N_max = 7
tau_max = 7   # should be an integer multiple of 1/s
s = 32        # controls the resolution in tau direction.

# paper configurations:

## full matrix:
### N_max = 60
### tau_max = 60.5
### s = 128

## zoom matrix:
### N_max = 20
### tau_max = 20.5
### s = 128

###############################################################################
###############################################################################
###############################################################################

N_values = list(range(1,(N_max+1)))
tau_values = [x / s for x in range(1, int(s*(tau_max)+1))]

# Parallel execution
results = Parallel(n_jobs=-1)(
    delayed(compute_row)(t, tau_values, N_values) for t in range(len(tau_values))
)

fidelity_matrix = np.zeros((len(tau_values),len(N_values)))
# Update matrix
for t_idx, row in results:
    fidelity_matrix[t_idx, :] = row


data = {
    'N_values': N_values,
    'tau_values': tau_values,
    'fidelity_matrix': fidelity_matrix.tolist()
}
with open(os.path.join(DATA_DIR,"fidelity_matrix_data.json"), 'w') as f:
    json.dump(data, f)
print(" > finished.")
