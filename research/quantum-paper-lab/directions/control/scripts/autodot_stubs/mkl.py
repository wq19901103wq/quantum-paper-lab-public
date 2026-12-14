"""Minimal mkl stub for macOS: author code only uses mkl.set_num_threads.

Intel MKL Python package is Linux/Intel-only; Apple Silicon has no wheel.
Keeping author sources untouched by shadowing the module is the least-change
compatibility shim.
"""


def set_num_threads(_n):
    pass