"""Ejemplo: perfil de suelo con nivel freático y esfuerzos in situ."""

from geotecnia_nsr10.suelo import Estrato, PerfilSuelo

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
