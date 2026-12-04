"""Ayuda en línea de la app, en tres niveles (inspirada en la ayuda de GEO5):

1. El signo ? de cada dato: el parámetro help de los widgets de Streamlit.
2. El botón ? de cada cuadro: abre una ventana con la teoría del cuadro
   (boton_ayuda o encabezado).
3. La página Ayuda: todos los temas en un árbol, con buscador.

Los textos están en la carpeta ayuda/, un archivo Markdown por tema (con
ecuaciones en LaTeX entre signos $), para poder corregirlos sin tocar el
código. ARBOL define el orden y los títulos.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import streamlit as st

CARPETA = Path(__file__).parent / "ayuda"
PAGINA_AYUDA = "paginas/ayuda.py"

ARBOL = {
    "Uso de la aplicación": {
        "uso": "Cómo usar la aplicación y la ayuda",
        "convenciones": "Unidades y convenciones",
    },
    "Entradas comunes": {
        "perfil": "Perfil de suelo y esfuerzos",
    },
    "Teoría": {
        "capacidad": "Capacidad portante",
        "zapatas": "Diseño estructural de zapatas",
        "asentamientos": "Asentamientos",
        "spt": "Ensayo SPT: correcciones y correlaciones",
        "cpt": "Ensayo CPT: clasificación y correlaciones",
        "licuacion": "Potencial de licuación con el SPT",
        "empujes": "Empujes de tierras",
        "muros": "Muros de contención: estabilidad",
        "muros_diseno": "Muros de contención: diseño estructural",
        "pantallas": "Pantallas (tablestacas) en arena",
        "taludes": "Estabilidad de taludes",
        "pilotes": "Pilotes: capacidad axial",
        "pilotes_lateral": "Pilotes: asentamiento y carga lateral",
        "grupos_pilotes": "Grupos de pilotes: capacidad y asentamiento",
        "dado_pilotes": "Dado sobre pilotes y diseño estructural del pilote",
    },
    "Normativa": {
        "nsr10": "NSR-10: numerales y tablas usados",
    },
}
TITULOS = {clave: titulo for temas in ARBOL.values() for clave, titulo in temas.items()}


@st.cache_data
def texto(clave: str) -> str:
    return (CARPETA / f"{clave}.md").read_text(encoding="utf-8")


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def buscar(consulta: str) -> list[str]:
    """Temas cuyo título o texto contienen todas las palabras de la consulta
    (sin distinguir mayúsculas ni tildes)."""
    palabras = _sin_tildes(consulta).split()
    return [clave for clave, titulo in TITULOS.items()
            if all(p in _sin_tildes(titulo + " " + texto(clave)) for p in palabras)]


@st.dialog("Ayuda", width="large")
def _ventana(clave: str):
    st.markdown(f"### {TITULOS[clave]}")
    st.markdown(texto(clave))
    st.page_link(PAGINA_AYUDA, label="Abrir en la página de ayuda", icon=":material/menu_book:",
                 query_params={"tema": clave})


def boton_ayuda(clave: str, sufijo: str = ""):
    """Botón ? que abre la teoría del tema en una ventana."""
    if st.button("?", key=f"ayuda_{clave}_{sufijo}", help=f"Ayuda: {TITULOS[clave]}"):
        _ventana(clave)


def encabezado(titulo: str, clave: str, nivel: str = "subheader"):
    """Título de un cuadro con su botón ? a la derecha. nivel: title, header,
    subheader o markdown (texto en negrilla, para títulos dentro de pestañas).

    Va en un contenedor horizontal: el título ocupa el espacio libre y el
    botón solo su ancho, así que el ? se ve completo aun en columnas angostas."""
    with st.container(horizontal=True, vertical_alignment="center", wrap=False):
        if nivel == "markdown":
            st.markdown(f"**{titulo}**", width="stretch")
        else:
            getattr(st, nivel)(titulo, width="stretch")
        boton_ayuda(clave, sufijo=titulo)
