#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Aug 15 10:57:33 2023

@author: live_ke
"""
import sys, re

from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeKyiv, FakeTorino, FakeFez, FakeBrisbane
from qiskit_ibm_runtime import QiskitRuntimeService
from qiskit_ibm_runtime.ibm_backend import IBMBackend


def parse_bool( val ):
    if(val == 'True'):
        val = True
    elif(val == 'False'):
        val = False
    else:
        print('True/False value not given!')
        sys.exit()
    return val

def check_pull( line, string ):
    val = None
    if(string in line):
        val = re.sub(r"[\n\t\s]*", "", line[line.find('=')+1:])
    return val

fakeBackends = {
    "FakeKyiv" : FakeKyiv(),
    "FakeTorino" : FakeTorino(),   
    "FakeFez" : FakeFez(),
    "FakeBrisbane" : FakeBrisbane()  
}

class EMSettings( ):
    """
    Settings for Error Mitigation
    
    Parameters
    ----------
    **kwargs
        trex : bool
            Whether to do Twirled Readout Error Extinction. Default False.
        twirl : bool
            Whether to do Pauli Twirling to enforce stochastic Pauli Noise Channels. Default False.
        base_ol : int
            Base optimization level for transpiler, currently based on Qiskit 0.45. 
            Expects int in [0,3]. 0 should not be used unless you know what you're doing. Default 3.
        dd : bool
            Whether to do Dynamical Decoupling. Currently not working for most hardware. Default False.
        zne : bool
            Whether to do Zero Noise Extrapolation. Currently implemented via redundant cx gates. Default False.
        ncirc : int
            Number of circuits to use in trex/twirl. Default 16
        backend : bool
            Choice of backend. For simulations or debug runs, use 'Fake_simulator'. Default 'Fake_simulator'.
        cx_layers : list[int]
            Number of redundant cx gates to use in zne. Default [1,3,5]
        num_shots : int
            Number of shots to sample circuits. Distributed across ncirc. Default 1e5
        debug : bool
            Sets all parameters to default.
    
    Attributes
    ----------
    See parameters. Additional attributes include:
        keys : list[str]
            keys expected in file which can be used to initialize settings.
        backend : QiskitBackend
            Either a simulator or a real qiskit backend.
    
    
    Methods
    -------
        default()
            Set default
        from_dict( dict )
            Returns to default and sets from dictionary containing expected kwargs
        from_file( str )
            Sets default and sets from file with structure 
                key = value
    """
    def __init__( self, **kwargs ):
        self.keys =  ['trex', 'twirl', 'base_ol', 'dd', 'zne', 'ncirc', 'backend']
        self.keys += ['cx_layers', 'num_shots']
                
        self.from_dict( kwargs )
        
        self.self_consistency( )
    
    def default( self ):
        """
        Generate all internal attributes besides keys. 

        Returns
        -------
        None.

        """
        self.trex = True
        self.twirl = True
        self.base_ol = 3
        self.dd = True
        self.zne = True
        self.ncirc = 16
        self.backend = 'FakeKyiv'
        self.cx_layers = [1,3,5]
        self.num_shots = int(1.6e4)
        
        
    def from_dict( self, dictionary ):
        self.default()
        for key, value in dictionary.items():
            key = key.lower()
            
            if( key == 'file' ):
                self.from_file( value )
                break
            
            if( key == 'debug' ):
                self.default( )
                break
            
            if( key == 'trex' ):
                self.trex = value
            
            if( key == 'twirl' ):
                self.twirl = value
            
            if( key == 'base_ol' ):
                self.base_ol = value
            
            if( key == 'dd' ):
                self.dd = value
            
            if( key == 'zne' ):
                self.zne = value
                
            if( key == 'ncirc' ):
                self.ncirc = value
                
            if( key == 'backend' ):
                self.backend = value
                
            if( key == 'cx_layers' ):
                self.cx_layers = value
            
            if( key == 'num_shots' ):
                self.num_shots = value
            
    def from_file( self, file ):
        params = dict()
        with open(file,'r') as f:
            for lineNo, line in enumerate(f):
                for key in self.keys:
                    tmp = check_pull( line, key )
                    if(tmp != None):
                        params[key] = tmp
                        
        self.from_dict( params )
    
    def self_consistency( self ):
        
        if( self.zne ):
            if( self.cx_layers == None ):
                self.cx_layers = [1,3,5]
        else:
            if( self.cx_layers == None ):
                self.cx_layers == [1]
        
        if( (self.trex or self.twirl) and self.ncirc == 1 ):
            sys.exit('Manual TREX or CX Twirls must have more than one sampled circuit')
        
        if(type(self.backend)!=IBMBackend or 'Fake' in self.backend):       
            if('ibm' in self.backend):
                #APITOKEN = ''
                
                #QiskitRuntimeService.save_account(channel='ibm_quantum', token=APITOKEN, overwrite = True)
                
                service = QiskitRuntimeService(
                    channel='ibm_quantum',
                )
                self.backend = service.backend( self.backend )
            else:
                if( 'Fake' in self.backend ):
                    self.backend = fakeBackends[self.backend]
                    self.backend = AerSimulator.from_backend( self.backend )
                else:
                    self.backend = AerSimulator.from_backend( self.backend )
        if "ecr" in self.backend.operation_names:
            self.gate_twirl = "ecr"
        elif "cz" in self.backend.operation_names:
            self.gate_twirl = "cz"
        
    def print( self ):
        print('trex: \t\t\t',       self.trex)
        print('twirl: \t\t\t',      self.twirl)
        print('base_ol: \t\t',      self.base_ol)
        print('dd: \t\t\t\t',       self.dd)
        print('zne: \t\t\t',        self.zne)
        print('ncirc: \t\t\t',      self.ncirc)
        print('backend: \t\t',      self.backend.name)
        print('cx_layers: \t\t',    self.cx_layers)
        print('num_shots: \t\t',    self.num_shots)