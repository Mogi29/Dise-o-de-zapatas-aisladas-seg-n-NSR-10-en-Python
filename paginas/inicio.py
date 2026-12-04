"""Página de inicio: lanzador de módulos en cuadrícula de tarjetas, con un
ícono por módulo (idea tomada del lanzador de programas de GEO5; dibujo,
colores y textos propios)."""

import unicodedata

import streamlit as st

from iconos_app import icono

st.title("Geotecnia NSR-10")
st.caption("Suite de módulos de diseño geotécnico según el Reglamento Colombiano de Construcción "
           "Sismo Resistente NSR-10, con un mismo motor de cálculo: la librería `geotecnia_nsr10`.")

# (clave del ícono y de la página, título, sección, tema de ayuda, descripción, disponible)
MODULOS = [
    ("zapatas", "Zapatas aisladas", "Cimentaciones", "zapatas",
     "Dimensionamiento en planta, capacidad portante con perfil de suelo y nivel freático, "
     "asentamientos y diseño estructural con despiece y cantidades.", True),
    ("pilotes", "Pilotes", "Cimentaciones", "pilotes",
     "Capacidad axial por punta y fricción (Meyerhof, Vesić, alfa, beta y lambda) con los factores "
     "de la NSR-10, fricción negativa, asentamiento y carga lateral.", True),
    ("grupo_pilotes", "Grupos de pilotes", "Cimentaciones", "grupos_pilotes",
     "Capacidad del grupo (suma, bloque y eficiencia), reparto con el dado rígido, asentamiento "
     "y diseño estructural del dado y de los pilotes.", True),
    ("asentamientos", "Asentamientos", "Cimentaciones", "asentamientos",
     "Incremento de esfuerzo, asentamiento inmediato (Schmertmann), consolidación por subcapas "
     "y curva de asentamiento en el tiempo de una cimentación rectangular.", True),
    ("muros", "Muros de contención", "Estructuras de contención", "muros",
     "Muros en voladizo y de gravedad: volcamiento, deslizamiento, excentricidad y capacidad "
     "portante con la Tabla H.6.9-1, sismo y refuerzo del voladizo.", True),
    ("empujes", "Empujes de tierras", "Estructuras de contención", "empujes",
     "Coeficientes de Rankine, Coulomb y Mononobe-Okabe y diagrama de presiones sobre un perfil "
     "con nivel freático y sobrecarga.", True),
    ("pantallas", "Pantallas", "Estructuras de contención", "pantallas",
     "Tablestacas en arena, en voladizo o ancladas: profundidad de empotramiento, fuerza en el "
     "ancla y momento máximo con el diagrama de presión neta.", True),
    ("taludes", "Taludes", "Estabilidad", "taludes",
     "Bishop simplificado, Spencer y Fellenius con búsqueda del círculo crítico en un perfil de estratos "
     "con nivel freático.", True),
    ("licuacion", "Licuación", "Estabilidad", "licuacion",
     "Factor de seguridad contra la licuación en cada ensayo SPT (Youd et al., 2001), con la "
     "corrección por finos, la magnitud y el tamizado de la NSR-10.", True),
    ("spt", "Ensayo SPT", "Ensayos de campo", "spt",
     "Corrección a N60 y (N1)60 y correlaciones de ángulo de fricción, densidad relativa, "
     "resistencia no drenada y módulo de elasticidad.", True),
    ("cpt", "Ensayo CPT", "Ensayos de campo", "cpt",
     "Normalización de Robertson, clasificación por el índice Ic y correlaciones de su, OCR, "
     "phi, Dr y E a partir del ensayo de cono.", True),
    ("ayuda", "Ayuda y teoría", "Ayuda", "uso",
     "Teoría de cada módulo con sus ecuaciones, hipótesis y numerales de la NSR-10, con buscador.",
     True),
]

ESTILO = """
<style>
.mod-seccion {font-size: 0.95rem; margin: 1.2rem 0 0.5rem 0; opacity: 0.85;}
.mod-grilla {display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr));
             gap: 14px;}
.mod-tarjeta {position: relative; height: 168px; border: 1px solid rgba(128,128,128,0.35);
              border-radius: 12px; display: flex; flex-direction: column; align-items: center;
              justify-content: center; text-align: center; padding: 10px 8px 8px 8px;
              transition: box-shadow .15s, transform .15s, border-color .15s;}
.mod-tarjeta:hover {box-shadow: 0 4px 14px rgba(0,0,0,0.15); transform: translateY(-2px);
                    border-color: rgba(36,80,110,0.7);}
.mod-tarjeta a.mod-enlace {position: absolute; inset: 0; z-index: 1; border-radius: 12px;}
.mod-titulo {font-weight: 600; font-size: 0.95rem; line-height: 1.2; margin-top: 10px;
             min-height: 2.3em; display: flex; align-items: center;}
.mod-sub {font-size: 0.75rem; opacity: 0.6; margin-top: 4px;}
.mod-tarjeta a.mod-ayuda {position: absolute; top: 6px; right: 10px; z-index: 2;
             font-weight: 700; font-size: 0.9rem; text-decoration: none; color: inherit;
             opacity: 0.55; padding: 0 4px;}
.mod-tarjeta a.mod-ayuda:hover {opacity: 1;}
.mod-proximo svg {filter: grayscale(1); opacity: 0.5;}
.mod-proximo .mod-titulo {opacity: 0.55;}
</style>
"""


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def _tarjeta(clave, titulo, seccion, tema, descripcion, disponible) -> str:
    if disponible:
        enlace = (f'<a class="mod-enlace" href="{clave}" target="_self" '
                  f'aria-label="Abrir {titulo}"></a>')
        sub = seccion
        clase = "mod-tarjeta"
    else:
        enlace = ""
        sub = "En preparación"
        clase = "mod-tarjeta mod-proximo"
    ayuda = (f'<a class="mod-ayuda" href="ayuda?tema={tema}" target="_self" '
             f'title="Ayuda: {titulo}">?</a>') if tema else ""
    return (f'<div class="{clase}" title="{descripcion}">{enlace}{ayuda}{icono(clave)}'
            f'<div class="mod-titulo">{titulo}</div><div class="mod-sub">{sub}</div></div>')


aplicaciones, acerca = st.tabs(["Aplicaciones", "Cómo se usa"])

with aplicaciones:
    consulta = st.text_input("Buscar módulo", placeholder="Buscar: pilotes, Bishop, SPT...",
                             label_visibility="collapsed")
    palabras = _sin_tildes(consulta).split()
    visibles = [m for m in MODULOS
                if all(p in _sin_tildes(f"{m[1]} {m[2]} {m[4]}") for p in palabras)]

    # Una sola cuadrícula: primero los módulos disponibles, luego los que están en preparación.
    visibles.sort(key=lambda m: not m[5])
    titulo = f"{len(visibles)} módulo(s)" if palabras else "Todos los módulos"
    html = [ESTILO, f'<div class="mod-seccion">{titulo}</div><div class="mod-grilla">']
    html += [_tarjeta(*m) for m in visibles]
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)
    if palabras and not visibles:
        st.info("Ningún módulo coincide con la búsqueda.")

with acerca:
    st.markdown(
        "- Haga clic en la tarjeta de un módulo, o elíjalo en el menú lateral, y llene los cuadros "
        "de entrada de arriba hacia abajo.\n"
        "- El **?** de cada tarjeta abre la teoría del módulo en la página de ayuda.\n"
        "- Dentro de cada módulo, cada dato tiene un signo **?** con su explicación y cada cuadro "
        "un botón **?** que abre la teoría del cálculo.\n"
        "- Las verificaciones muestran el valor calculado, el límite de la NSR-10 y si cumple; al "
        "final de cada módulo está la memoria de cálculo.\n"
        "- Todos los módulos usan la librería `geotecnia_nsr10`, validada con pruebas automáticas "
        "contra ejemplos resueltos de los libros de texto.")
    st.subheader("En preparación")
    st.markdown(
        "- Pilotes: curvas p-y no lineales, capacidad a tracción y flexión del pilote con la carga "
        "lateral.\n"
        "- Ensayo CPT y licuación a partir del CPT.\n"
        "- Asentamientos de una cimentación cualquiera en su propia página.\n"
        "- Taludes con sobrecargas, nivel freático inclinado y sismo seudoestático.\n"
        "- Exportar la memoria de cálculo a Word o PDF.")
