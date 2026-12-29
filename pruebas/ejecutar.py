"""Ejecuta todas las pruebas, varias a la vez.

Uso: python3 pruebas/ejecutar.py [textos que filtran por nombre...]
"""

import concurrent.futures
import io
import os
import pathlib
import sys
import unittest

CARPETA = pathlib.Path(__file__).resolve().parent


def casos(grupo):
    for prueba in grupo:
        if isinstance(prueba, unittest.TestSuite):
            yield from casos(prueba)
        else:
            yield prueba


def ejecutar(prueba):
    salida = io.StringIO()
    resultado = unittest.TextTestRunner(stream=salida, verbosity=0).run(prueba)
    return prueba.id(), resultado.wasSuccessful(), bool(resultado.skipped), salida.getvalue()


def main():
    filtros = sys.argv[1:] or [""]
    todas = casos(unittest.defaultTestLoader.discover(str(CARPETA)))
    elegidas = [p for p in todas if any(f in p.id() for f in filtros)]
    if not elegidas:
        print("Ninguna prueba coincide.")
        return 2
    fallos = saltadas = 0
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as hilos:
        for nombre, bien, saltada, salida in hilos.map(ejecutar, elegidas):
            print("SALTADA" if saltada else "bien   " if bien else "FALLO  ", nombre, flush=True)
            saltadas += saltada
            if not bien:
                fallos += 1
                print(salida)
    print(f"\n{len(elegidas)} pruebas, {fallos} fallos, {saltadas} saltadas")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
