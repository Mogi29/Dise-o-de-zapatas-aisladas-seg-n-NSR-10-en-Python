"""Ejemplo: perfil de suelo con nivel freático, esfuerzos in situ y diseño
de una zapata con la capacidad portante calculada sobre el perfil."""

from geotecnia_nsr10.suelo import Estrato, PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata

perfil = PerfilSuelo(
    estratos=[
        Estrato(espesor=3.0, gamma=16.5, nombre="Arena seca"),
        Estrato(espesor=4.0, gamma=17.5, gamma_sat=19.25, phi=32, nombre="Arena saturada"),
        Estrato(espesor=5.0, gamma=17.0, gamma_sat=18.0, c=25, nombre="Arcilla"),
    ],
    nivel_freatico=3.0,
)

print(perfil.resumen())
print()
print(f"Esfuerzo efectivo a 1.5 m (nivel de una zapata): {perfil.esfuerzo_efectivo(1.5):.1f} kPa")
print(f"Esfuerzo efectivo en la mitad de la arcilla (9.5 m): {perfil.esfuerzo_efectivo(9.5):.1f} kPa")

# Zapata sobre un perfil de arena con el nivel freático a 2 m (1 m bajo la base)
arena = PerfilSuelo(
    [Estrato(espesor=10.0, gamma=18, gamma_sat=20, phi=30, nombre="Arena")],
    nivel_freatico=2.0,
)
r = disenar_zapata(Cargas(PD=600, PL=300), Columna(0.40, 0.40), perfil=arena, FS=3,
                   opciones=Opciones(Df=1.0))
print()
print(r.resumen())
