"""Íconos de los módulos para la página de inicio: un esquema del problema
dentro de un marco redondeado, en SVG. Dibujo y colores propios; de GEO5
solo se toma la idea de un ícono con el esquema de cada programa."""

from __future__ import annotations

# Paleta: marco azul acero, fondo arena (cielo claro arriba, suelo abajo),
# estructura en gris, cargas y superficies de falla en amarillo.
MARCO = "#24506e"
LINEA = "#2b2b2b"
SUELO = "#a8895a"
RELLENO = "#d8c08c"
ESTRUCTURA = "#f4f4f2"
ACENTO = "#e8b923"
AGUA = "#3f86c0"

_FLECHA = (f'<marker id="flecha" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" '
           f'markerHeight="4" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="{LINEA}"/></marker>')


def _marco(clave: str, contenido: str) -> str:
    g = f"fondo_{clave}"
    return (
        f'<svg viewBox="0 0 64 64" width="56" height="56" xmlns="http://www.w3.org/2000/svg">'
        f'<defs><linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#f7f3e8"/><stop offset="1" stop-color="#d9c79c"/>'
        f'</linearGradient>{_FLECHA}</defs>'
        f'<rect x="3" y="3" width="58" height="58" rx="12" fill="url(#{g})" '
        f'stroke="{MARCO}" stroke-width="4"/>'
        f'<g stroke-linejoin="round">{contenido}</g></svg>'
    )


def _terreno(y: float) -> str:
    return f'<line x1="7" y1="{y}" x2="57" y2="{y}" stroke="{SUELO}" stroke-width="2"/>'


def _rect(x, y, w, h, relleno=ESTRUCTURA) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{relleno}" '
            f'stroke="{LINEA}" stroke-width="1.8"/>')


_DIBUJOS = {
    "zapatas": (
        _terreno(24)
        + _rect(28, 9, 8, 32) + _rect(15, 40, 34, 8)
        + f'<path d="M17 51 Q32 63 47 51" fill="none" stroke="{ACENTO}" stroke-width="2.5" '
          f'stroke-dasharray="4 2.5"/>'
    ),
    "pilotes": (
        _terreno(20)
        + _rect(19, 13, 26, 8) + _rect(29, 21, 6, 30)
        + f'<path d="M29 51 L32 56 L35 51 Z" fill="{ESTRUCTURA}" stroke="{LINEA}" stroke-width="1.5"/>'
        + "".join(f'<line x1="{x}" y1="{y + 5}" x2="{x}" y2="{y}" stroke="{ACENTO}" stroke-width="2.2"/>'
                  for y in (26, 34, 42) for x in (25, 39))
    ),
    "grupo_pilotes": (
        _terreno(20)
        + "".join(_rect(x, 21, 6, 32) for x in (15, 29, 43))
        + _rect(11, 13, 42, 9)
    ),
    "muros": (
        f'<path d="M30 15 H57 V51 H30 Z" fill="{RELLENO}" opacity="0.8"/>'
        + f'<line x1="30" y1="15" x2="57" y2="15" stroke="{SUELO}" stroke-width="2"/>'
        + f'<line x1="7" y1="42" x2="24" y2="42" stroke="{SUELO}" stroke-width="2"/>'
        + _rect(24, 11, 6, 36) + _rect(13, 46, 36, 7)
    ),
    "empujes": (
        f'<path d="M22 10 V54 H48 Z" fill="{ACENTO}" opacity="0.85" stroke="{LINEA}" stroke-width="1.5"/>'
        + "".join(f'<line x1="{x}" y1="{y}" x2="24" y2="{y}" stroke="{LINEA}" stroke-width="1.6" '
                  f'marker-end="url(#flecha)"/>' for x, y in ((44, 49), (37, 38), (30, 27)))
        + _rect(15, 10, 7, 44)
    ),
    "pantallas": (
        f'<path d="M33 12 H57 V57 H7 V38 H33 Z" fill="{RELLENO}" opacity="0.8"/>'
        + f'<line x1="33" y1="12" x2="57" y2="12" stroke="{SUELO}" stroke-width="2"/>'
        + f'<line x1="7" y1="38" x2="31" y2="38" stroke="{SUELO}" stroke-width="2"/>'
        + f'<line x1="32" y1="8" x2="32" y2="55" stroke="{LINEA}" stroke-width="3.5"/>'
        + f'<line x1="32" y1="18" x2="52" y2="27" stroke="{ACENTO}" stroke-width="2.4"/>'
        + _rect(50, 24, 5, 7)
    ),
    "taludes": (
        f'<path d="M7 19 H22 L42 45 H57 V57 H7 Z" fill="{RELLENO}" opacity="0.8" '
        f'stroke="{SUELO}" stroke-width="2"/>'
        + f'<path d="M14 19 A27 27 0 0 0 49 45" fill="none" stroke="{ACENTO}" stroke-width="2.8"/>'
        + f'<circle cx="44" cy="12" r="1.8" fill="{LINEA}"/>'
        + f'<line x1="44" y1="12" x2="31" y2="40" stroke="{LINEA}" stroke-width="1" stroke-dasharray="2 2"/>'
    ),
    "spt": (
        _terreno(18)
        + "".join(f'<line x1="7" y1="{y}" x2="57" y2="{y}" stroke="{SUELO}" stroke-width="1" '
                  f'stroke-dasharray="3 2"/>' for y in (31, 43))
        + f'<line x1="32" y1="13" x2="32" y2="45" stroke="{LINEA}" stroke-width="2"/>'
        + f'<rect x="25" y="7" width="14" height="7" rx="1" fill="{MARCO}"/>'
        + _rect(29, 44, 6, 11)
        + f'<text x="44" y="29" font-family="Arial, sans-serif" font-size="13" font-weight="700" '
          f'fill="{LINEA}">N</text>'
    ),
    "ayuda": (
        f'<text x="32" y="45" text-anchor="middle" font-family="Arial, sans-serif" font-size="36" '
        f'font-weight="700" fill="{MARCO}">?</text>'
    ),
    "asentamientos": (
        f'<path d="M7 22 H18 Q32 34 46 22 H57" fill="none" stroke="{SUELO}" stroke-width="2"/>'
        + _rect(22, 18, 20, 7)
        + f'<path d="M14 35 Q32 50 50 35" fill="none" stroke="{ACENTO}" stroke-width="2.2" '
          f'stroke-dasharray="4 2.5"/>'
        + f'<line x1="32" y1="27" x2="32" y2="38" stroke="{LINEA}" stroke-width="1.6" '
          f'marker-end="url(#flecha)"/>'
    ),
    "licuacion": (
        _terreno(22)
        + f'<g transform="rotate(10 32 16)">{_rect(25, 7, 14, 16)}</g>'
        + "".join(f'<path d="M8 {y} q6 -4 12 0 t12 0 t12 0 t12 0" fill="none" stroke="{AGUA}" '
                  f'stroke-width="2"/>' for y in (34, 43, 52))
    ),
    "cpt": (
        _terreno(18)
        + f'<line x1="24" y1="8" x2="24" y2="44" stroke="{LINEA}" stroke-width="3"/>'
        + f'<path d="M20 44 H28 L24 54 Z" fill="{ESTRUCTURA}" stroke="{LINEA}" stroke-width="1.6"/>'
        + f'<polyline points="36,19 44,25 39,31 50,37 44,43 54,52" fill="none" stroke="{ACENTO}" '
          f'stroke-width="2.4"/>'
    ),
}


def icono(clave: str) -> str:
    """SVG del ícono del módulo `clave` (una de las claves de _DIBUJOS)."""
    return _marco(clave, _DIBUJOS[clave])
