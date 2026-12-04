"""Quantum Computing Engine: circuit builder + Qiskit Aer local simulator.

Every circuit this engine runs is a simulation. Real-hardware backends are
a separate, explicitly-labeled integration point (see ADR 0001/README):
this module never presents a simulated result as if it came from hardware.
"""
