"""Interpretación de un sondeo (SPT o CPT) en parámetros de diseño por estrato.

Los ensayos dan parámetros punto a punto; el diseño (zapatas, pilotes,
muros) necesita un valor por estrato. Para cada estrato del perfil se toman
las lecturas que caen dentro de él y:

- si la mayoría son de comportamiento granular (con phi): phi = promedio de
  phi, c = 0 y, si el ensayo lo da (CPT), E = promedio de E';
- si la mayoría son de comportamiento fino (con su): c = promedio de su,
  phi = 0 (análisis no drenado, a corto plazo).

Un estrato sin lecturas conserva sus parámetros. Se usa el promedio
aritmético, como en la interpretación manual de un perfil; el usuario puede
preferir un valor más conservador (por ejemplo el percentil inferior).
"""

from __future__ import annotations

from dataclasses import replace

from ..suelo import PerfilSuelo

PHI_MAX = 49.0  # Estrato exige phi < 50; las correlaciones pueden pasarse en arenas muy densas


def perfil_interpretado(sondeo) -> tuple[PerfilSuelo, list[dict]]:
    """Perfil con c, phi (y E) promediados del sondeo en cada estrato, y una
    tabla con lo que se hizo en cada uno. Sirve para SondeoSPT y SondeoCPT."""
    perfil = sondeo.perfil
    filas = sondeo.tabla()
    techo, nuevos, tabla = 0.0, [], []
    for i, e in enumerate(perfil.estratos):
        base = techo + e.espesor
        ultimo = i == len(perfil.estratos) - 1
        hasta = base + 1e-9 if ultimo else base - 1e-9  # el fondo del perfil pertenece al último estrato
        dentro = [x for x in filas if techo - 1e-9 <= x["z"] < hasta]
        granular = [x for x in dentro if x.get("phi") is not None]
        fino = [x for x in dentro if x.get("su") is not None]
        fila = {"estrato": e.nombre or f"Estrato {i + 1}", "z1": techo, "z2": base, "lecturas": len(dentro),
                "tipo": "sin lecturas", "c": e.c, "phi": e.phi, "E": e.E}
        if granular and len(granular) >= len(fino):
            phi = sum(x["phi"] for x in granular) / len(granular)
            Es = [x["E"] for x in granular if x.get("E") is not None]
            E = sum(Es) / len(Es) if Es else e.E
            fila.update(tipo="granular", c=0.0, phi=min(phi, PHI_MAX), E=E)
        elif fino:
            fila.update(tipo="fino", c=sum(x["su"] for x in fino) / len(fino), phi=0.0)
        nuevos.append(replace(e, c=fila["c"], phi=fila["phi"], E=fila["E"]))
        tabla.append(fila)
        techo = base
    return PerfilSuelo(nuevos, perfil.nivel_freatico, perfil.gamma_w), tabla
