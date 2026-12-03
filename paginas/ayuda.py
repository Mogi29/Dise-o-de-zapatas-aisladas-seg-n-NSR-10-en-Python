"""Página de ayuda: todos los temas en un árbol, con buscador (como la
ventana de ayuda de GEO5). El tema abierto va en la URL (?tema=...), así que
las ventanas de ayuda de cada módulo pueden enlazar directo a un tema."""

import streamlit as st

from ayuda_app import ARBOL, TITULOS, buscar, texto

st.title("Ayuda y teoría")

tema = st.query_params.get("tema", "uso")
if tema not in TITULOS:
    tema = "uso"


def abrir(clave: str):
    st.query_params["tema"] = clave


izq, der = st.columns([1, 2], gap="large")
with izq:
    consulta = st.text_input("Buscar", placeholder="Bishop, punzonamiento, Mononobe...",
                             help="Busca en los títulos y en el texto de todos los temas, "
                                  "sin distinguir mayúsculas ni tildes.")
    if consulta.strip():
        resultados = buscar(consulta)
        st.caption(f"{len(resultados)} tema(s) con \"{consulta.strip()}\"")
        grupos = [("Resultados", {c: TITULOS[c] for c in resultados})]
    else:
        grupos = list(ARBOL.items())
    for seccion, temas in grupos:
        st.markdown(f"**{seccion}**")
        for clave, titulo in temas.items():
            st.button(titulo, key=f"tema_{clave}", type="tertiary", on_click=abrir, args=(clave,),
                      icon=":material/arrow_right:" if clave == tema else ":material/article:")

with der:
    st.header(TITULOS[tema])
    st.markdown(texto(tema))
