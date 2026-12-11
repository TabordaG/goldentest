"""Ponto de entrada do executável (PyInstaller). Sem argumentos abre a interface; com argumentos é a linha de comando."""
import multiprocessing
import sys

from goldentest.__main__ import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    for fluxo in (sys.stdout, sys.stderr):             # console do Windows: ✔ ✘ “ ” sem erro de codificação
        if fluxo is not None and hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
