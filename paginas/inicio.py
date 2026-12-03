"""Página de inicio: los módulos de la suite, como el lanzador de programas
de GEO5."""

import streamlit as st

st.title("Geotecnia NSR-10")
st.write("Suite de módulos de diseño geotécnico según el Reglamento Colombiano de Construcción "
         "Sismo Resistente NSR-10. Cada módulo resuelve un problema y todos comparten el mismo "
         "motor de cálculo, la librería de Python `geotecnia_nsr10`, validada con pruebas "
         "automáticas contra ejemplos resueltos de los libros de texto.")

MODULOS = [
    ("paginas/zapatas.py", "Zapatas aisladas", ":material/foundation:",
     "Dimensionamiento en planta, capacidad portante con perfil de suelo y nivel freático, "
     "asentamientos y diseño estructural con despiece y cantidades."),
    ("paginas/pilotes.py", "Pilotes", ":material/vertical_align_bottom:",
     "Capacidad axial de un pilote individual por punta y fricción (Meyerhof, Vesić, alfa, beta "
     "y lambda) con los factores de la NSR-10, fricción negativa, asentamiento y carga lateral."),
    ("paginas/grupo_pilotes.py", "Grupos de pilotes", ":material/view_module:",
     "Capacidad del grupo con la NSR-10 (suma, bloque y eficiencia), reparto de la carga con el dado "
     "rígido, asentamiento del grupo y diseño estructural del dado y de los pilotes."),
    ("paginas/muros.py", "Muros de contención", ":material/fence:",
     "Muros en voladizo y de gravedad: volcamiento, deslizamiento, excentricidad y capacidad "
     "portante con la Tabla H.6.9-1, sismo con Mononobe-Okabe y refuerzo del muro en voladizo."),
    ("paginas/empujes.py", "Empujes de tierras", ":material/east:",
     "Coeficientes de Rankine, Coulomb y Mononobe-Okabe y diagrama de presiones sobre un perfil "
     "de suelo con nivel freático y sobrecarga."),
    ("paginas/taludes.py", "Taludes", ":material/landslide:",
     "Bishop simplificado y Fellenius con búsqueda del círculo crítico en un perfil de "
     "estratos con nivel freático."),
    ("paginas/spt.py", "Ensayo SPT", ":material/straighten:",
     "Corrección del número de golpes a N60 y (N1)60 y correlaciones de ángulo de fricción, "
     "densidad relativa, resistencia no drenada y módulo de elasticidad."),
    ("paginas/ayuda.py", "Ayuda y teoría", ":material/help:",
     "Teoría de cada módulo con sus ecuaciones, hipótesis y numerales de la NSR-10, con buscador."),
]

columnas = st.columns(3)
for i, (pagina, titulo, icono, descripcion) in enumerate(MODULOS):
    with columnas[i % 3].container(border=True, height="stretch"):
        st.page_link(pagina, label=f"**{titulo}**", icon=icono)
        st.caption(descripcion)

st.subheader("Cómo se usa")
st.markdown(
    "- Elija el módulo en el menú lateral y llene los cuadros de entrada de arriba hacia abajo.\n"
    "- Cada dato tiene un signo **?** con su explicación y cada cuadro un botón **?** que abre la "
    "teoría del cálculo, como en GEO5.\n"
    "- Las verificaciones muestran el valor calculado, el límite de la NSR-10 y si cumple; al final "
    "de cada módulo está la memoria de cálculo.")

st.subheader("En preparación")
st.markdown(
    "- Pilotes: curvas p-y no lineales, capacidad a tracción y flexión del pilote con la carga lateral.\n"
    "- Licuación de arenas a partir del SPT.\n"
    "- Asentamientos de una cimentación cualquiera en su propia página.\n"
    "- Taludes con sobrecargas, nivel freático inclinado y sismo seudoestático.\n"
    "- Exportar la memoria de cálculo a Word o PDF.")
