"""Run with: python -m unittest discover -t . -s tests

Only the standard library and the bundled modules are needed. The bundled
protobuf falls back to its pure Python version where its Windows binary
cannot load. If another protobuf is installed, add -S to keep it out.
"""
import logging
import pathlib
import sys

SRC = pathlib.Path(__file__).resolve().parent.parent / "src"
for path in (SRC, SRC / "modules"):
    sys.path.insert(0, str(path))

logging.disable(logging.CRITICAL)
