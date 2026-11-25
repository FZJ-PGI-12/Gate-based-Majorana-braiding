import numpy as np

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

def eps1(time,tau):
    if time < tau:
        return time / tau
    elif time < 3 * tau:
        return 1
    elif time < 4 * tau:
        return 4 - time / tau
    else:
        return 0

def eps2(time,tau):
    if time < 2 * tau:
        return 0
    elif time < 3 * tau:
        return -2 + time / tau
    elif time < 5 * tau:
        return 1
    else:
        return 6 - time / tau

def eps3(time,tau):
    if time < tau:
        return 1
    elif time < 2 * tau:
        return 2 - time / tau
    elif time < 4 * tau:
        return 0
    elif time < 5 * tau:
        return -4 + time / tau
    else:
        return 1

def rxx(theta):
    circ = QuantumCircuit(2)
    circ.h(0)
    circ.h(1)
    circ.cx(1, 0)
    circ.rz(theta, 0)
    circ.cx(1, 0)
    circ.h(1)
    circ.h(0)
    return circ.decompose()

def ryy(theta):
    circ = QuantumCircuit(2)
    circ.rz(-np.pi/2, 0)
    circ.rz(-np.pi/2, 1)
    circ.append(rxx(theta), [0,1])
    circ.rz(np.pi/2, 0)
    circ.rz(np.pi/2, 1)
    return circ.decompose()

def rxy(theta):
    circ = QuantumCircuit(2)
    circ.rz(-np.pi/2, 1)
    circ.append(rxx(theta), [0,1])
    circ.rz(np.pi/2, 1)
    return circ.decompose()

def braiding_circuit(N,tau):
    """Returns braiding trotterization circuit for U.

    Parameters:
        N (int): Number of trotter steps.
        tau (float): Timescale of the braiding protocol.

    Returns:
        QuantumCircuit: Trotterized braiding circuit approximating U.
    """
    circ = QuantumCircuit(2)
    Delta_t = tau / N
    # add circuit for times from 0 to 2tau
    for n in range(2*N):
        time = (n+1/2)*Delta_t
        circ.rz(2*Delta_t*eps3(time=time,tau=tau), 1)
        circ.append(rxy(2*Delta_t*eps1(time=time,tau=tau)), [0,1])
    # add circuit for times from 2tau to 4tau
    for n in range(2*N):
        time = (n+1/2+2*N)*Delta_t
        circ.append(ryy(2*Delta_t*eps2(time=time,tau=tau)), [0,1])
        circ.append(rxy(2*Delta_t*eps1(time=time,tau=tau)), [0,1])
    # add circuit for times from 4tau to 6tau
    for n in range(2*N):
        time = (n+1/2+4*N)*Delta_t
        circ.rz(2*Delta_t*eps3(time=time,tau=tau), 1)
        circ.append(ryy(2*Delta_t*eps2(time=time,tau=tau)), [0,1])
    return circ

def braid_gate():
    """Returns the optimal braid gate S.

    Returns:
        QuantumCircuit: Circuit implementing the braid gate S.
    """
    S = QuantumCircuit(2)
    S.rz(np.pi/2,0)
    return S.decompose()







    
    
