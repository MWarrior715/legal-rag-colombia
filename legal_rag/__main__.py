"""Punto de entrada: `python -m legal_rag <cmd>`."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())