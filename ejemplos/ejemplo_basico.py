"""Ejemplo: zapata cuadrada para una columna de 40 x 40 cm.

Ejecutar desde la raíz del repositorio:
    python ejemplos/ejemplo_basico.py
"""

from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales, Opciones, ParametrosSuelo, disenar_zapata

# Caso 1: presión admisible dada por el estudio de suelos
r = disenar_zapata(
    cargas=Cargas(PD=600, PL=300),
    columna=Columna(0.40, 0.40),
    q_adm=250,
    materiales=Materiales(fc=21, fy=420),
    opciones=Opciones(Df=1.5),
)
print(r.resumen())
print()

# Caso 2: capacidad portante calculada con parámetros del suelo, zapata rectangular y momento
r2 = disenar_zapata(
    cargas=Cargas(PD=500, PL=250, MxD=40, MxL=20),
    columna=Columna(0.50, 0.30),
    suelo=ParametrosSuelo(c=10, phi=28, gamma=18, FS=3),
    opciones=Opciones(Df=1.5, relacion_LB=1.3),
)
print(r2.resumen())
print(f"\nqu suelo = {r2.geotecnia['qu']:.0f} kPa, q_adm = {r2.geotecnia['q_adm']:.0f} kPa")
