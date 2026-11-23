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

def ryx(theta):
	circ = QuantumCircuit(2)
	circ.rz(-np.pi/2, 0)
	circ.append(rxx(theta), [0,1])
	circ.rz(np.pi/2, 0)
	return circ.decompose()

def ryzx(theta):
	circ = QuantumCircuit(3)
	circ.rz(-np.pi/2, 0)
	circ.h(0)
	circ.h(2)
	circ.cx(2, 1)
	circ.cx(1, 0)
	circ.rz(theta, 0)
	circ.cx(1, 0)
	circ.cx(2, 1)
	circ.h(2)
	circ.h(0)
	circ.rz(np.pi/2, 0)
	return circ.decompose()

''' returns braiding trotterization circuit for U '''
def braiding_circuit(N,tau):
    circ = QuantumCircuit(4)
    Delta_t = tau / N
    # add circuit for times from 0 to 2tau
    for n in range(2*N):
        time = (n+1/2)*Delta_t
        circ.append(ryzx(2*Delta_t*eps3(time=time,tau=tau)), [1,2,3])
        circ.append(ryx(2*Delta_t*eps1(time=time,tau=tau)), [1,2])
    # add circuit for times from 2tau to 4tau
    for n in range(2*N):
        time = (n+1/2+2*N)*Delta_t
        circ.append(ryx(2*Delta_t*eps2(time=time,tau=tau)), [0,1])
        circ.append(ryx(2*Delta_t*eps1(time=time,tau=tau)), [1,2])
    # ad circuit for times from 4tau to 6tau
    for n in range(2*N):
        time = (n+1/2+4*N)*Delta_t
        circ.append(ryzx(2*Delta_t*eps3(time=time,tau=tau)), [1,2,3])
        circ.append(ryx(2*Delta_t*eps2(time=time,tau=tau)), [0,1])
    return circ

''' returns the optimal braid gate B '''
def braid_gate():
    circ = QuantumCircuit(4)
    circ.append(ryzx(-np.pi/2), [0,1,2])
    return circ

''' returns preparation circuit for a basis ground state '''
def basis_proj():
    prep = QuantumCircuit(4)
    prep.rx(np.pi/2,1)
    prep.z(3)
    prep.cx(1, 3)
    prep.x(3)
    prep.h(2)
    prep.cx(1, 2)
    prep.h(2)
    return prep

''' returns the statevector of a basis ground state '''
def basis_vect(i1,i3,i4):
    state = Statevector.from_label(f"{i4}{i3}0{i1}")
    prep = basis_proj()
    return state.evolve(prep)


''' returns the praparation circuit for the minimum state ( cos(phi/2) |min1> + sin(phi/2) |min2> ) '''
def min_prep(phi):
    prep = QuantumCircuit(4)
    prep.rx(np.pi/2,0)
    prep.cx(0,2)
    prep.ry(phi,0)
    prep.append(basis_proj(),[0,1,2,3])
    return prep

''' returns the initial Hamiltonian as a circuit '''
def H0():
    H = QuantumCircuit(4)
    H.y(1)
    H.z(2)
    H.x(3)
    return H


    
    
