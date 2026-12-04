"""Módulo de grupos de pilotes: capacidad del grupo (NSR-10 H.4.4.1), reparto
de la carga con un dado rígido, asentamiento del grupo y diseño estructural del
dado y de los pilotes (NSR-10 C.15). Marco de cuadros de flujo_app.py (sin
etapas)."""

import math
from types import SimpleNamespace

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Circle, Rectangle

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo
from geotecnia_nsr10.pilotes import (CONDICIONES, CONSTRUCCION, DISIPACION, EFICIENCIAS, SECCIONES, TIPOS,
                                     GrupoPilotes, Pilote, asentamiento_grupo_cpt, asentamiento_grupo_meyerhof,
                                     asentamiento_grupo_vesic, asentamiento_pilote, capacidad_grupo,
                                     cargas_por_pilote, consolidacion_grupo, disenar_dado, disenar_pilote,
                                     repartir_carga)
from geotecnia_nsr10.pilotes.resortes import grupo_resortes
from geotecnia_nsr10.suelo import PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales
from utilidades_app import (COLORES_ESTRATOS, COLUMNAS, DEFECTOS_ASENTAMIENTO_PILOTE, DEFECTOS_FS_PILOTE,
                            DEFECTOS_METODOS_PILOTE, config_estratos, entradas_asentamiento_pilote,
                            entradas_factores_seguridad, entradas_metodos_pilote, es_punta, estratos_desde_tabla,
                            mostrar_tabla, opcion_condicion_pilote, opciones_metodos_pilote)

encabezado("Grupos de pilotes", "grupos_pilotes", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, None, 0.0, 28.0, None, None, None, None, None, None],
    ["Arcilla media", 7.5, 17.5, 18.0, 50.0, 0.0, None, None, None, None, None, None],
    ["Arena densa", 12.0, 19.0, 20.0, 0.0, 34.0, 50000.0, None, None, None, None, None],
    ["Arcilla firme", 6.0, 19.0, 19.0, 120.0, 0.0, None, 0.20, 0.04, 0.70, 2.0, None],
], columns=list(COLUMNAS))

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 1),
    Cuadro("agua", "Agua", ":material/water_drop:", 1),
    Cuadro("geometria", "Pilotes y grupo", ":material/view_module:", 2),
    Cuadro("cargas", "Cargas y columna", ":material/download:", 2),
    Cuadro("dado", "Dado y pilote", ":material/foundation:", 2),
    Cuadro("metodos", "Métodos de cálculo", ":material/tune:", 3),
    Cuadro("fs", "Factores de seguridad", ":material/shield:", 3),
    Cuadro("capacidad", "Capacidad del grupo", ":material/bar_chart:", 4),
    Cuadro("reparto", "Cargas en los pilotes", ":material/scatter_plot:", 4),
    Cuadro("asentamiento", "Asentamiento", ":material/south:", 4),
    Cuadro("resortes", "Método de resortes", ":material/linear_scale:", 4),
    Cuadro("diseno_dado", "Diseño del dado", ":material/square_foot:", 4),
    Cuadro("diseno_pilote", "Diseño del pilote", ":material/straighten:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]

f = Flujo("grupo_pilotes", CUADROS, comun={
    "condicion": list(CONDICIONES)[0], "estratos": ESTRATOS_INICIALES, "hay_nf": True, "nf": 2.0,
    "seccion": list(SECCIONES)[0], "D": 0.50, "L": 16.0, "tipo": list(TIPOS)[0], "z_cab": 1.5, "fc_p": 21.0,
    "n1": 3, "n2": 3, "s": 1.50,
    "PD": 2400.0, "PL": 900.0, "E_sis": 0.0, "MxD": 0.0, "MxL": 0.0, "MyD": 0.0, "MyL": 0.0,
    "c1_col": 0.50, "c2_col": 0.50,
    "metodo_ef": list(EFICIENCIAS)[0], "nc_propio": False, "Nc": 9.0,
    "fc_d": 28.0, "fy": 420.0, "borde": None, "recub": 0.15, "emp": 0.10,
    "disipacion": list(DISIPACION)[1], "construccion": None,
    "N60": 0.0, "qc": 0.0, "subcapas": True, "esp": 0.5, "s_max": 50.0,
    "H_res": 60.0, "nh_res": 6000.0, "union_res": "empotrada",
    **DEFECTOS_METODOS_PILOTE, **DEFECTOS_ASENTAMIENTO_PILOTE, **DEFECTOS_FS_PILOTE,
})


def nombre_estrato(perfil, e):
    return e.nombre or f"Estrato {perfil.estratos.index(e) + 1}"


def si_no(valor: bool) -> str:
    return "sí" if valor else "no"


def borde_minimo(D: float) -> float:
    return math.ceil((D / 2 + 0.075) * 100 - 1e-6) / 100


def borde_de(d) -> float:
    """Borde dado o, si está vacío, D (no menos del mínimo)."""
    return d.borde if d.borde is not None else max(d.D, borde_minimo(d.D))


def construccion_de(d) -> str:
    """Construcción dada o, si está vacía, la que corresponde al tipo de pilote."""
    if d.construccion is not None:
        return d.construccion
    return list(CONSTRUCCION)[0 if d.tipo == "preexcavado" else 1]


# ---------------------------------------------------------------------------
# Cuadros de entrada
# ---------------------------------------------------------------------------
with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "grupos_pilotes")
        f.cuadro_configuracion([opcion_condicion_pilote()],
                               "Normativa: NSR-10, H.4.4.1, H.4.7, H.4.9 y C.15. Teoría: Das, capítulo de pilotes.")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Estratos de arriba hacia abajo; el perfil debe llegar al menos hasta la punta de los pilotes y, "
                   "para la consolidación, por debajo de 2L/3. En arcillas saturadas (análisis no drenado) ponga "
                   "phi = 0 y c = cu. E lo usan el método de Vesić y el asentamiento elástico; Cc, Cr, e0 y OCR la "
                   "consolidación del grupo (OCR también el método beta).")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0, step=0.1,
                     help="Medida desde la superficie del perfil. Bajo el nivel freático se usa gamma_sat y los "
                          "esfuerzos efectivos descuentan la presión de poros.")

    elif f.activo == "geometria":
        encabezado("Pilote", "pilotes")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.selectbox, "seccion", "Sección", list(SECCIONES), format_func=SECCIONES.get,
                 help="Circular: pilotes vaciados en sitio. Cuadrada: pilotes prefabricados.")
        f.widget(c2.number_input, "D", "D: diámetro o lado [m]", min_value=0.20, max_value=2.0, step=0.05,
                 help="Diámetro de la sección circular o lado de la cuadrada.")
        f.widget(c3.number_input, "L", "L: longitud bajo el dado [m]", min_value=2.0, max_value=60.0, step=0.5,
                 help="De la cara inferior del dado a la punta.")
        f.widget(c1.selectbox, "tipo", "Tipo de pilote", list(TIPOS), format_func=TIPOS.get,
                 help="Define el K por defecto de la fricción en suelos con fricción: K0 en preexcavados, 1.2 K0 "
                      "en hincados de bajo desplazamiento y 1.4 K0 en los de alto desplazamiento.")
        f.widget(c2.number_input, "z_cab", "Profundidad de la cara inferior del dado [m]", min_value=0.0,
                 max_value=10.0, step=0.1,
                 help="Allí arrancan los pilotes y su fricción. El dado ocupa la altura h por encima; el relleno "
                      "que quede sobre él también carga los pilotes.")
        f.widget(c3.number_input, "fc_p", "f'c del pilote [MPa]", min_value=14.0, max_value=60.0, step=1.0,
                 help="Da el módulo Ep = 4700 raíz(f'c) (C.8.5.1) y se usa en el diseño estructural del pilote "
                      "(C.15.11).")
        st.caption("Pilotes de concreto. Para perfiles de acero use la página de pilotes individuales.")
        encabezado("Grupo", "grupos_pilotes", nivel="markdown")
        g1, g2, g3 = st.columns(3)
        f.widget(g1.number_input, "n1", "Pilotes en x (n1)", min_value=1, max_value=10, step=1,
                 help="Número de pilotes en la dirección x (la de c1 y de Mx).")
        f.widget(g2.number_input, "n2", "Pilotes en y (n2)", min_value=1, max_value=10, step=1,
                 help="Número de pilotes en la dirección y.")
        f.widget(g3.number_input, "s", "Separación entre centros s [m]", min_value=0.25, max_value=10.0, step=0.05,
                 help="La misma en las dos direcciones. Das: en la práctica, mínimo 2.5 D y de ordinario de 3 a "
                      "3.5 D.")

    elif f.activo == "cargas":
        encabezado("Cargas de la columna", "dado_pilotes")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "PD", "Carga muerta PD [kN]", min_value=0.0, step=50.0,
                 help="De servicio, sin mayorar. El peso del dado y del relleno sobre él se suman aparte.")
        f.widget(c2.number_input, "PL", "Carga viva PL [kN]", min_value=0.0, step=50.0, help="De servicio, sin mayorar.")
        f.widget(c3.number_input, "E_sis", "Fuerza sísmica axial E del pilote más cargado [kN]", min_value=0.0,
                 step=10.0, help="Del análisis sísmico de la estructura: la parte del vuelco que le llega al pilote. "
                                 "Se revisa en compresión (C.15-4 y C.15-5) y en tracción (C.15-6). 0 si no hay sismo.")
        m1, m2, m3, m4 = st.columns(4)
        f.widget(m1.number_input, "MxD", "MxD [kN·m]", step=10.0,
                 help="Momento de carga muerta que produce excentricidad en x: ex = Mx / P.")
        f.widget(m2.number_input, "MxL", "MxL [kN·m]", step=10.0, help="Momento de carga viva en la dirección x.")
        f.widget(m3.number_input, "MyD", "MyD [kN·m]", step=10.0,
                 help="Momento de carga muerta que produce excentricidad en y: ey = My / P.")
        f.widget(m4.number_input, "MyL", "MyL [kN·m]", step=10.0, help="Momento de carga viva en la dirección y.")
        encabezado("Columna", "dado_pilotes", nivel="markdown")
        k1, k2, _ = st.columns(3)
        f.widget(k1.number_input, "c1_col", "c1 (dirección x) [m]", min_value=0.15, max_value=3.0, step=0.05,
                 help="Lado de la columna en la dirección x.")
        f.widget(k2.number_input, "c2_col", "c2 (dirección y) [m]", min_value=0.15, max_value=3.0, step=0.05,
                 help="Lado de la columna en la dirección y.")

    elif f.activo == "dado":
        encabezado("Dado", "dado_pilotes")
        dd = f.datos()
        d1, d2, d3 = st.columns(3)
        f.widget(d1.number_input, "fc_d", "f'c del dado [MPa]", min_value=17.5, max_value=50.0, step=3.5,
                 help="Resistencia especificada a la compresión del concreto del dado.")
        f.widget(d2.number_input, "fy", "fy [MPa]", min_value=280.0, max_value=520.0, step=10.0,
                 help="Resistencia a la fluencia del refuerzo del dado y de los pilotes.")
        f.widget(d3.number_input, "borde", "Borde: del centro de los pilotes exteriores al borde [m]",
                 min_value=borde_minimo(dd.D), max_value=3.0, step=0.05,
                 placeholder=f"{max(dd.D, borde_minimo(dd.D)):.2f} (= D)",
                 help="Vacío: D. Debe dejar al menos 7.5 cm de concreto por fuera del pilote (C.7.7.1). Lo usual "
                      "es D o un poco más.")
        f.widget(d1.number_input, "recub", "Del fondo del dado al refuerzo inferior [m]", min_value=0.10,
                 max_value=0.40, step=0.01,
                 help="Incluye el empotramiento de los pilotes: el refuerzo inferior del dado pasa por encima de "
                      "sus cabezas.")
        f.widget(d2.number_input, "emp", "Empotramiento de los pilotes en el dado [m]", min_value=0.0,
                 max_value=0.30, step=0.01,
                 help="Cuánto entra la cabeza del pilote en el dado. Debe ser menor que la distancia al refuerzo "
                      "inferior.")
        encabezado("Pilote: datos del diseño estructural", "dado_pilotes", nivel="markdown")
        p1, p2 = st.columns(2)
        f.widget(p1.radio, "disipacion", "Capacidad de disipación de energía de la estructura", list(DISIPACION),
                 format_func=DISIPACION.get, horizontal=True,
                 help="Fija la cuantía, la longitud del refuerzo y los estribos de la Tabla C.15.11-1.")
        if dd.construccion is None:  # muestra la que corresponde al tipo de pilote
            f.comun["construccion"] = construccion_de(dd)
        f.widget(p2.radio, "construccion", "Construcción del pilote", list(CONSTRUCCION),
                 format_func=CONSTRUCCION.get,
                 help="Vaciado en sitio: Tabla C.15.11-1. Prefabricado de concreto reforzado: C.15.11.5.4 (cuantía "
                      "de 0.01 en toda la longitud).")

    elif f.activo == "metodos":
        encabezado("Métodos de capacidad axial", "pilotes")
        entradas_metodos_pilote(f)
        encabezado("Eficiencia del grupo", "grupos_pilotes", nivel="markdown")
        e1, e2 = st.columns(2)
        f.widget(e1.selectbox, "metodo_ef", "Método de eficiencia", list(EFICIENCIAS), format_func=EFICIENCIAS.get,
                 help="Reduce la suma de los pilotes en el tercer criterio de H.4.4.1 b). Son fórmulas para pilotes "
                      "de fricción; sin reducción solo se justifica en pilotes de punta o en arenas sueltas a medias.")
        nc_propio = f.widget(e2.checkbox, "nc_propio", "Nc* propio para la base del bloque en arcilla",
                             help="Por defecto, Nc* sale de la Figura 11.41 de Das (de 5.2 a 9) según la "
                                  "profundidad de la base y la forma del bloque.")
        f.widget(e2.number_input, "Nc", "Nc*", min_value=5.0, max_value=9.5, step=0.05, disabled=not nc_propio)

    elif f.activo == "fs":
        encabezado("Factores de seguridad", "pilotes")
        entradas_factores_seguridad(f, f.valor("condicion"))


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def calcular() -> SimpleNamespace:
    """Capacidad del grupo, cargas, dado y pilote. Lanza ValueError si los
    datos no permiten calcular el grupo; los errores del dado y del pilote se
    guardan aparte."""
    d = f.datos()
    nf = d.nf if d.hay_nf else None
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    pilote = Pilote(d.D, d.L, d.seccion, d.tipo, d.z_cab, "concreto", d.fc_p)
    grupo = GrupoPilotes(pilote, int(d.n1), int(d.n2), d.s)
    opciones = dict(opciones_metodos_pilote(d), condicion=d.condicion, FS_punta=getattr(d, f"fsp_{d.condicion}"),
                    FS_fuste=getattr(d, f"fss_{d.condicion}"))
    rg = capacidad_grupo(perfil, grupo, d.metodo_ef, Nc=d.Nc if d.nc_propio else None,
                         metodo_punta=d.metodo_punta, **opciones)
    cargas = Cargas(d.PD, d.PL, d.MxD, d.MxL, d.MyD, d.MyL)
    columna = Columna(d.c1_col, d.c2_col)
    materiales = Materiales(fc=d.fc_d, fy=d.fy)
    cargas_por_pilote(grupo, cargas)  # revisa los momentos con una sola fila de pilotes

    # El anclaje del refuerzo del pilote puede subir la altura del dado, y la
    # altura cambia las cargas de los pilotes: se repite hasta que la barra del
    # pilote no cambie.
    dado = est = error_dado = error_pilote = barra = None
    W_dado = W_relleno = 0.0
    for _ in range(3):
        try:
            dado = disenar_dado(grupo, columna, cargas, materiales, borde=borde_de(d), recubrimiento=d.recub,
                                empotramiento=d.emp, barra_pilote=barra)
            z_sup = d.z_cab - dado.h
            W_dado = dado.peso
            W_relleno = dado.B * dado.L * perfil.esfuerzo_total(z_sup) if z_sup > 0 else 0.0
        except ValueError as e:
            dado, error_dado = None, str(e)
        filas = cargas_por_pilote(grupo, cargas, peso_dado=W_dado + W_relleno)
        try:
            est = disenar_pilote(pilote, filas, E=d.E_sis, fy=d.fy, disipacion=d.disipacion,
                                 construccion=construccion_de(d))
        except ValueError as e:
            est, error_pilote = None, str(e)
        if dado is None or est is None or est.refuerzo["barra"] == barra:
            break
        barra = est.refuerzo["barra"]

    servicio = [x["servicio"] for x in filas]
    return SimpleNamespace(d=d, perfil=perfil, pilote=pilote, grupo=grupo, rg=rg, r=rg.individual, cargas=cargas,
                           columna=columna, dado=dado, est=est, error_dado=error_dado, error_pilote=error_pilote,
                           filas=filas, W_dado=W_dado, W_relleno=W_relleno, Q_max=max(servicio), Q_min=min(servicio),
                           Q_total=d.PD + d.PL + W_dado + W_relleno)


def calcular_asentamiento(c: SimpleNamespace) -> SimpleNamespace:
    d, r, grupo, perfil = c.d, c.r, c.grupo, c.perfil
    Q_pilote = c.Q_total / grupo.n + r.Qn
    Qwp, Qws = repartir_carga(Q_pilote, r.Qp, r.Qs) if r.Qs > 0 else (Q_pilote, 0.0)
    Es = d.Es if d.Es is not None else es_punta(perfil, c.pilote)
    a = asentamiento_pilote(c.pilote, Qwp, Qws, Es=Es, mu_s=d.mu_s, xi=d.xi)
    elasticos = {"Vesić: raíz(Bg/D) se": asentamiento_grupo_vesic(a.se, grupo.Bg, d.D)}
    meyerhof = asentamiento_grupo_meyerhof(c.Q_total, grupo.Lg, grupo.Bg, d.L, d.N60) if d.N60 > 0 else None
    cpt = asentamiento_grupo_cpt(c.Q_total, grupo.Lg, grupo.Bg, d.L, d.qc * 1000) if d.qc > 0 else None
    if meyerhof:
        elasticos["Meyerhof, con el SPT"] = meyerhof["sg"]
    if cpt:
        elasticos["Con el CPT"] = cpt["sg"]
    s_elastico = max(elasticos.values())
    area_dado = c.dado.B * c.dado.L if c.dado else grupo.ancho_x * grupo.ancho_y
    Q_neto = max(c.Q_total - perfil.esfuerzo_efectivo(d.z_cab) * area_dado, 0.0)
    cons = aviso_cons = None
    if any(e.Cc is not None for e in perfil.estratos):
        try:
            cons = consolidacion_grupo(perfil, Q_neto, grupo.Lg, grupo.Bg, d.z_cab, d.L,
                                       espesor_subcapa=d.esp if d.subcapas else None)
        except ValueError as e:
            aviso_cons = str(e)
    Sc = cons["Sc"] if cons else 0.0
    s_total = s_elastico + Sc
    cumple = None if d.s_max == 0 else s_total * 1000 <= d.s_max
    return SimpleNamespace(Q_pilote=Q_pilote, a=a, elasticos=elasticos, meyerhof=meyerhof, cpt=cpt,
                           s_elastico=s_elastico, Q_neto=Q_neto, cons=cons, aviso_cons=aviso_cons, Sc=Sc,
                           s_total=s_total, cumple=cumple)


c = error = None
try:
    c = calcular()
except ValueError as e:
    error = str(e)


# ---------------------------------------------------------------------------
# Dibujo: corte y planta del grupo
# ---------------------------------------------------------------------------
def dibujar_seccion(ax, perfil: PerfilSuelo, grupo: GrupoPilotes, dado, columna: Columna, z_cab: float):
    """Corte del grupo en la dirección x: estratos, pilotes, dado y reparto 2:1
    de la carga desde 2L/3 (consolidación). Profundidad hacia abajo."""
    pil = grupo.pilote
    zf = perfil.profundidad_total
    z0 = z_cab + 2 * pil.L / 3
    B = dado.B if dado else grupo.ancho_x
    h = dado.h if dado else 0.0
    ancho = grupo.ancho_x
    W = max(B / 2 + 1.0, (ancho + max(zf - z0, 0.0)) / 2 + 0.5, 0.3 * zf)
    z = 0.0
    for i, e in enumerate(perfil.estratos):
        ax.add_patch(Rectangle((-W, z), 2 * W, e.espesor, fc=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],
                               ec="0.3", lw=0.6, zorder=0))
        datos = f"cu = {e.c:g} kPa" if e.phi == 0 else f"phi = {e.phi:g}°"
        ax.text(-W + 0.15, z + e.espesor / 2, f"{nombre_estrato(perfil, e)}\n{datos}", fontsize=6.5, va="center",
                zorder=5)
        z += e.espesor
    for x in sorted({x for x, _ in grupo.posiciones}):
        ax.add_patch(Rectangle((x - pil.D / 2, z_cab), pil.D, pil.L, fc="0.55", ec="0.2", zorder=3))
    z_sup = z_cab - h
    if dado:
        ax.add_patch(Rectangle((-B / 2, z_sup), B, h, fc="0.45", ec="0.2", zorder=4))
    tope = min(z_sup, 0.0) - 0.6
    ax.add_patch(Rectangle((-columna.c1 / 2, tope), columna.c1, z_sup - tope, fc="0.3", ec="0.2", zorder=4))
    if z0 < zf:
        ax.plot([-ancho / 2, ancho / 2], [z0, z0], color="tab:red", lw=2, zorder=6)
        for signo in (-1, 1):
            ax.plot([signo * ancho / 2, signo * (ancho + zf - z0) / 2], [z0, zf], color="tab:red", ls="--",
                    lw=1.2, zorder=6)
        ax.text(ancho / 2 + 0.15, z0 - 0.15, "carga a 2L/3", color="tab:red", fontsize=7, va="bottom", zorder=6)
    nf = perfil.nivel_freatico
    if nf is not None and nf <= zf:
        ax.axhline(nf, color="tab:blue", ls="--", lw=1, zorder=2)
    ax.axhline(0, color="0.2", lw=1)
    ax.set_xlim(-W, W)
    ax.set_ylim(zf, tope - 0.5)
    ax.set_xlabel("x [m]", fontsize=8)
    ax.set_ylabel("Profundidad z [m]", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.set_title("Corte en x (escala vertical distinta de la horizontal)", fontsize=8)


def dibujar_planta(ax, grupo: GrupoPilotes, dado, columna: Columna, filas: list[dict]):
    """Planta del dado con los pilotes numerados y su carga de servicio."""
    pil = grupo.pilote
    if dado:
        B, L = dado.B, dado.L
        ax.add_patch(Rectangle((-B / 2, -L / 2), B, L, fill=False, lw=2, label="Dado"))
    else:
        B, L = grupo.ancho_x, grupo.ancho_y
    ax.add_patch(Rectangle((-grupo.ancho_x / 2, -grupo.ancho_y / 2), grupo.ancho_x, grupo.ancho_y, fill=False,
                           ls=":", lw=1.5, ec="tab:green", label="Bloque"))
    for x in filas:
        px, py = x["x"], x["y"]
        if pil.seccion == "circular":
            ax.add_patch(Circle((px, py), pil.D / 2, fc="0.75", ec="0.2", zorder=3))
        else:
            ax.add_patch(Rectangle((px - pil.D / 2, py - pil.D / 2), pil.D, pil.D, fc="0.75", ec="0.2", zorder=3))
        ax.text(px, py, str(x["pilote"]), ha="center", va="center", fontsize=7, zorder=6)
        ax.text(px, py - pil.D / 2 - 0.04, f"{x['servicio']:.0f} kN", ha="center", va="top", fontsize=6,
                color="tab:blue" if x["servicio"] >= 0 else "tab:red", zorder=6)
    c1, c2 = columna.c1, columna.c2
    # semitransparente: deja ver el pilote que quede debajo de la columna
    ax.add_patch(Rectangle((-c1 / 2, -c2 / 2), c1, c2, fc="0.3", ec="0.2", alpha=0.55, zorder=5, label="Columna"))
    if dado and dado.punzonamiento_columna["aplica"]:
        dd = dado.d
        ax.add_patch(Rectangle((-(c1 + dd) / 2, -(c2 + dd) / 2), c1 + dd, c2 + dd, fill=False, ls="--",
                               ec="tab:red", zorder=5, label="Perímetro crítico"))
    ax.set_xlim(-B / 2 - 0.3, B / 2 + 0.3)
    ax.set_ylim(-L / 2 - 0.3, L / 2 + 0.3)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]", fontsize=8)
    ax.set_ylabel("y [m]", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.set_title("Planta: carga de servicio de cada pilote", fontsize=8)
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=7, frameon=False)


with f.dibujo:
    if error is None:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.4, 1]})
        dibujar_seccion(a1, c.perfil, c.grupo, c.dado, c.columna, c.d.z_cab)
        dibujar_planta(a2, c.grupo, c.dado, c.columna, c.filas)
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
        st.caption(f"{c.grupo.n} pilotes; carga máxima de un pilote {c.Q_max:,.0f} kN de {c.rg.Q_adm_pilote:,.0f} kN "
                   "admisibles.")
    else:
        st.warning(f"No se puede dibujar el grupo: {error}")


# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
def lineas_memoria(c, s) -> list[str]:
    d, rg, filas = c.d, c.rg, c.filas
    cumple_capacidad = c.Q_max <= rg.Q_adm_pilote and c.Q_min >= 0
    lineas_cargas = ["CARGAS EN LOS PILOTES (dado rígido, NSR-10 H.4.4.1)",
                     f"Columna: PD = {d.PD:.1f} kN, PL = {d.PL:.1f} kN, MxD = {d.MxD:.1f}, MxL = {d.MxL:.1f}, "
                     f"MyD = {d.MyD:.1f}, MyL = {d.MyL:.1f} kN·m",
                     f"Peso del dado {c.W_dado:.1f} kN y del relleno sobre él {c.W_relleno:.1f} kN (en la carga muerta)",
                     f"{'Pilote':>6} {'x [m]':>7} {'y [m]':>7} {'D [kN]':>9} {'L [kN]':>9} {'D+L [kN]':>9}"]
    lineas_cargas += [f"{x['pilote']:>6} {x['x']:7.2f} {x['y']:7.2f} {x['D']:9.1f} {x['L']:9.1f} {x['servicio']:9.1f}"
                      for x in filas]
    lineas_cargas.append(f"Carga máxima {c.Q_max:.1f} kN, mínima {c.Q_min:.1f} kN; admisible por pilote "
                         f"{rg.Q_adm_pilote:.1f} kN -> {'cumple' if cumple_capacidad else 'NO CUMPLE'}")
    lineas_s = ["ASENTAMIENTO DEL GRUPO", f"Carga de servicio del grupo Qg = {c.Q_total:.1f} kN; "
                f"pilote individual con {s.Q_pilote:.1f} kN", s.a.resumen(),
                f"Vesić (grupo): sg = raíz(Bg/D) se = raíz({c.grupo.Bg:.3f}/{d.D:.3f}) x {s.a.se * 1000:.2f} = "
                f"{s.elasticos['Vesić: raíz(Bg/D) se'] * 1000:.2f} mm"]
    if s.meyerhof:
        lineas_s.append(f"Meyerhof (SPT, N60 = {d.N60:g}): q = {s.meyerhof['q']:.1f} kPa, I = {s.meyerhof['I']:.3f}, "
                        f"sg = {s.meyerhof['sg'] * 1000:.2f} mm")
    if s.cpt:
        lineas_s.append(f"CPT (qc = {d.qc:g} MPa): q = {s.cpt['q']:.1f} kPa, I = {s.cpt['I']:.3f}, "
                        f"sg = {s.cpt['sg'] * 1000:.2f} mm")
    if s.cons:
        lineas_s.append(f"Consolidación: carga neta {s.Q_neto:.1f} kN a z = {s.cons['z_inicio']:.2f} m, reparto 2:1")
        lineas_s += [f"  z = {x['z']:.2f} m, H = {x['H']:.2f} m, {x['estrato']}: sigma'0 = {x['sigma0']:.1f} kPa, "
                     f"Delta sigma = {x['dsigma']:.1f} kPa -> {x['S'] * 1000:.2f} mm" for x in s.cons["filas"]]
        lineas_s.append(f"Sc = {s.Sc * 1000:.2f} mm")
    lineas_s.append(f"Total (elástico mayor + consolidación) = {s.s_total * 1000:.1f} mm"
                    + ("" if s.cumple is None else
                       f"; admisible {d.s_max:g} mm -> {'cumple' if s.cumple else 'NO CUMPLE'}"))
    memorias = [rg.resumen(), "\n".join(lineas_cargas), "\n".join(lineas_s)]
    memorias += [c.dado.resumen()] if c.dado else []
    memorias += [c.est.resumen()] if c.est else []
    return memorias


RESULTADOS = ("capacidad", "reparto", "asentamiento", "resortes", "diseno_dado", "diseno_pilote", "memoria")
if f.activo in RESULTADOS:
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        d, rg, r = c.d, c.rg, c.r

        if f.activo == "capacidad":
            encabezado("Capacidad del grupo", "grupos_pilotes")
            m = st.columns(5)
            m[0].metric("Pilote individual, Q adm", f"{r.Q_adm:,.0f} kN",
                        help=f"Qp/{r.FS_punta:g} + Qs/{r.FS_fuste:g}, con Qp = {r.Qp:,.0f} kN y Qs = {r.Qs:,.0f} kN")
            m[1].metric("Eficiencia", f"{rg.eta:.3f}", help=EFICIENCIAS[d.metodo_ef])
            m[2].metric("Q adm del grupo", f"{rg.Q_adm_neta:,.0f} kN",
                        help=f"Gobierna: {rg.gobierna['criterio']}"
                             + (". Descontada la carga de arrastre n Qn." if rg.Qn > 0 else "."))
            m[3].metric("Q adm por pilote", f"{rg.Q_adm_pilote:,.0f} kN")
            m[4].metric("Carga máxima de un pilote", f"{c.Q_max:,.0f} kN",
                        help="D + L con el peso del dado y del relleno, repartida con el dado rígido (H.4.4.1).")
            if c.Q_max <= rg.Q_adm_pilote:
                st.success(f"Carga máxima {c.Q_max:,.0f} kN <= {rg.Q_adm_pilote:,.0f} kN admisibles por pilote: el "
                           f"grupo cumple ({c.Q_max / rg.Q_adm_pilote:.0%} de la capacidad admisible).")
            else:
                st.error(f"Carga máxima {c.Q_max:,.0f} kN > {rg.Q_adm_pilote:,.0f} kN admisibles por pilote: el grupo "
                         "no cumple. Aumente el número de pilotes, su longitud o su diámetro.")
            if c.Q_min < 0:
                st.error(f"Hay pilotes en tracción con las cargas de servicio (mínima {c.Q_min:,.0f} kN): no cuentan "
                         "como apoyo a menos que se diseñen para ello (H.4.4.1). Aumente la separación o el número "
                         "de pilotes.")
            if rg.Qn > 0:
                st.info(f"Fricción negativa: carga de arrastre del grupo n Qn = {rg.Qn:,.0f} kN, ya descontada de la "
                        "capacidad admisible (conservador: el peso del suelo encerrado por el grupo la limita).")
            for aviso in rg.avisos + [a for a in r.avisos if not a.startswith("Fricción negativa")]:
                st.warning(aviso)
            gobierna = rg.gobierna["clave"]
            mostrar_tabla([{"Criterio (NSR-10 H.4.4.1 b)": x["criterio"], "Qu [kN]": x["Qu"], "Q adm [kN]": x["Q_adm"],
                            "Gobierna": "sí" if x["clave"] == gobierna else ""} for x in rg.criterios],
                          {"Qu [kN]": 0, "Q adm [kN]": 0})
            st.markdown("**Eficiencias (Das, Tabla 11.17 y Ec. 11.118)**")
            mostrar_tabla([{"Método": EFICIENCIAS[k], "eta": v,
                            "Nota": "en uso" if k == d.metodo_ef else ("no aplica" if v is None else "")}
                           for k, v in rg.eficiencias.items()], {"eta": 3})
            with st.expander("Detalle del bloque de suelo"):
                b = rg.bloque
                st.caption(f"Bloque de {b['Lg']:.2f} x {b['Bg']:.2f} m, perímetro {b['perimetro']:.2f} m. Base en "
                           f"{b['estrato_base']}: {b['metodo_base']}, q = {b['q_base']:,.0f} kPa, "
                           f"{b['Q_base']:,.0f} kN; fuste {b['Q_fuste']:,.0f} kN.")
                mostrar_tabla([{"z sup [m]": t["z_sup"], "z inf [m]": t["z_inf"], "Estrato": t["estrato"],
                                "Resistencia": t["metodo"], "f sup [kPa]": t["f_sup"], "f inf [kPa]": t["f_inf"],
                                "Q [kN]": t["Q"]} for t in b["tramos"]],
                              {"f sup [kPa]": 1, "f inf [kPa]": 1, "Q [kN]": 0})

        elif f.activo == "reparto":
            encabezado("Cargas en los pilotes", "grupos_pilotes")
            st.caption(f"Dado rígido: P_i = P/n + Mx x_i / suma(x²) + My y_i / suma(y²) (H.4.4.1). La carga muerta "
                       f"incluye el peso del dado ({c.W_dado:,.0f} kN) y del relleno sobre él ({c.W_relleno:,.0f} kN). "
                       "Las reacciones mayoradas son las del diseño del dado y, como es usual, solo llevan las cargas "
                       "de la columna.")
            tabla_cargas = []
            for k, x in enumerate(c.filas):
                fila = {"Pilote": x["pilote"], "x [m]": x["x"], "y [m]": x["y"], "D [kN]": x["D"], "L [kN]": x["L"],
                        "D + L [kN]": x["servicio"]}
                if c.dado:
                    for nombre, R in c.dado.reacciones.items():
                        fila[f"{nombre} [kN]"] = R[k]
                tabla_cargas.append(fila)
            mostrar_tabla(tabla_cargas, {"D [kN]": 1, "L [kN]": 1, "D + L [kN]": 1, "1.4D [kN]": 1,
                                         "1.2D+1.6L [kN]": 1})

        elif f.activo == "resortes":
            encabezado("Método de resortes", "grupos_pilotes")
            st.caption("Dado rígido sobre pilotes modelados como vigas sobre resortes de Winkler (lateral) y con un "
                       "resorte axial kv = Q / se, con el asentamiento elástico del pilote bajo su carga de servicio. "
                       "Análisis en el plano x-z: V = D + L con el dado y el relleno, M = MxD + MxL y la fuerza "
                       "horizontal H.")
            r1, r2, r3 = st.columns(3)
            f.widget(r1.number_input, "H_res", "Fuerza horizontal H [kN]", min_value=0.0, step=10.0,
                     help="Carga horizontal de servicio en la base de la columna, en la dirección x.")
            f.widget(r2.number_input, "nh_res", "nh [kN/m3]", min_value=100.0, step=500.0,
                     help="Módulo de reacción horizontal k = nh z (Das, Tabla 11.15).")
            f.widget(r3.selectbox, "union_res", "Unión pilote-dado", ["empotrada", "articulada"],
                     help="Empotrada: el dado transmite momento a los pilotes. Articulada: solo fuerzas.")
            d = f.datos()
            Q_pilote = c.Q_total / c.grupo.n
            Qwp, Qws = repartir_carga(Q_pilote, r.Qp, r.Qs) if r.Qs > 0 else (Q_pilote, 0.0)
            Es = d.Es if d.Es is not None else es_punta(c.perfil, c.pilote)
            se = asentamiento_pilote(c.pilote, Qwp, Qws, Es=Es, mu_s=d.mu_s, xi=d.xi).se
            try:
                rr = grupo_resortes(c.pilote, [x for x, _ in c.grupo.posiciones], Q_pilote / se, c.Q_total,
                                    d.H_res, d.MxD + d.MxL, nh=d.nh_res, union=d.union_res)
            except ValueError as e:
                st.error(str(e))
                st.stop()
            m = st.columns(4)
            m[0].metric("kv por pilote", f"{Q_pilote / se / 1000:,.0f} MN/m", f"se = {se * 1000:.1f} mm",
                        delta_color="off")
            m[1].metric("Desplazamiento horizontal", f"{rr.u * 1000:.2f} mm")
            m[2].metric("Asentamiento del dado", f"{rr.w * 1000:.2f} mm")
            m[3].metric("Giro del dado", f"{rr.omega * 1000:.3f} mrad")
            mostrar_tabla([{"x [m]": p["x"], "N [kN]": p["N"], "H [kN]": p["H"], "M cabeza [kN·m]": p["M"],
                            "M máx [kN·m]": p["M_max"], "z M máx [m]": p["z_M_max"]} for p in rr.pilotes],
                          {"N [kN]": 1, "H [kN]": 1, "M cabeza [kN·m]": 1, "M máx [kN·m]": 1})
            st.caption("Los pilotes con la misma x aparecen una vez por cada fila en y y reciben lo mismo. Con la "
                       "unión empotrada, los momentos en las cabezas toman parte del momento del dado.")

        elif f.activo == "asentamiento":
            encabezado("Asentamiento del grupo", "grupos_pilotes")
            entradas_asentamiento_pilote(f, es_punta(c.perfil, c.pilote))
            a1, a2, a3 = st.columns(3)
            f.widget(a1.number_input, "N60", "N60 promedio bajo la punta (Meyerhof)", min_value=0.0, max_value=100.0,
                     step=1.0, help="En arenas: promedio en una profundidad Bg bajo la punta. 0: no se calcula.")
            f.widget(a2.number_input, "qc", "qc promedio bajo la punta (CPT) [MPa]", min_value=0.0, max_value=80.0,
                     step=0.5, help="En arenas: promedio en la zona de influencia. 0: no se calcula.")
            f.widget(a3.number_input, "s_max", "Asentamiento total admisible [mm] (0 = no verificar)", min_value=0.0,
                     max_value=500.0, step=5.0,
                     help="La NSR-10 (H.4.9.2) limita el asentamiento total calculado a 20 años a 300 mm en "
                          "construcciones aisladas y a 150 mm entre medianeros; los diferenciales de la Tabla "
                          "H.4.9-1 suelen exigir valores menores.")
            b1, b2 = st.columns(2)
            subcapas = f.widget(b1.checkbox, "subcapas", "Dividir los estratos compresibles en subcapas",
                                help="Das evalúa cada estrato en su punto medio. Con subcapas el incremento de "
                                     "esfuerzo se integra mejor; en estratos gruesos cerca de la carga el asentamiento "
                                     "sale mayor.")
            f.widget(b2.number_input, "esp", "Espesor de las subcapas [m]", min_value=0.1, max_value=5.0, step=0.1,
                     disabled=not subcapas)
            c.d = f.datos()
            s = calcular_asentamiento(c)
            m = st.columns(4)
            m[0].metric("Pilote individual se", f"{s.a.se * 1000:.1f} mm",
                        help=f"Vesić con {s.Q_pilote:,.0f} kN por pilote: la carga media"
                             + (" más la carga de arrastre." if r.Qn > 0 else "."))
            m[1].metric("Elástico del grupo", f"{s.s_elastico * 1000:.1f} mm", help="El mayor de los métodos calculados.")
            m[2].metric("Consolidación", f"{s.Sc * 1000:.1f} mm" if s.cons else "—")
            estado = "" if s.cumple is None else (" (cumple)" if s.cumple else " (no cumple)")
            m[3].metric("Total" + estado, f"{s.s_total * 1000:.1f} mm", help="Elástico más consolidación (NSR-10 H.4.8.4).")
            if s.cumple is False:
                st.error(f"El asentamiento total ({s.s_total * 1000:.1f} mm) pasa del admisible ({c.d.s_max:g} mm).")
            filas_s = [{"Asentamiento": k, "s [mm]": v * 1000} for k, v in s.elasticos.items()]
            if s.cons:
                filas_s.append({"Asentamiento": "Consolidación: carga neta a 2L/3, reparto 2:1", "s [mm]": s.Sc * 1000})
            mostrar_tabla(filas_s, {"s [mm]": 1})
            notas = [f"Carga de servicio del grupo Qg = {c.Q_total:,.0f} kN."]
            if s.meyerhof or s.cpt:
                ref = s.meyerhof or s.cpt
                notas.append(f"Meyerhof y CPT: q = Qg/(Lg Bg) = {ref['q']:,.0f} kPa e I = {ref['I']:.2f}.")
            if s.cons:
                notas.append(f"Consolidación con la carga neta {s.Q_neto:,.0f} kN (Qg menos el peso efectivo del suelo "
                             f"excavado para el dado), aplicada a z = {s.cons['z_inicio']:.2f} m.")
            st.caption(" ".join(notas))
            if s.aviso_cons:
                st.warning(s.aviso_cons)
            elif s.cons and not s.cons["filas"]:
                st.caption("Ningún estrato con Cc queda por debajo de 2L/3: no hay asentamiento por consolidación.")
            elif not s.cons:
                st.caption("No hay estratos con Cc en el perfil: no se calcula la consolidación.")
            if s.cons and s.cons["filas"]:
                with st.expander("Consolidación por capas"):
                    mostrar_tabla([{"z [m]": x["z"], "H [m]": x["H"], "Estrato": x["estrato"],
                                    "sigma'0 [kPa]": x["sigma0"], "Delta sigma [kPa]": x["dsigma"],
                                    "sigma'p [kPa]": x["sigma_p"], "S [mm]": x["S"] * 1000} for x in s.cons["filas"]],
                                  {"sigma'0 [kPa]": 1, "Delta sigma [kPa]": 1, "sigma'p [kPa]": 1, "S [mm]": 2})

        elif f.activo == "diseno_dado":
            encabezado("Diseño del dado", "dado_pilotes")
            dado = c.dado
            if dado is None:
                st.error(f"Dado: {c.error_dado}")
                st.stop()
            m = st.columns(5)
            m[0].metric("B (x)", f"{dado.B:.2f} m")
            m[1].metric("L (y)", f"{dado.L:.2f} m")
            m[2].metric("h", f"{dado.h:.2f} m", help=f"d = {dado.d:.3f} m")
            m[3].metric("Peso propio", f"{dado.peso:,.0f} kN")
            m[4].metric("Estado", "Cumple" if dado.cumple else "No cumple")

            def fila_cortante(nombre, x):
                return {"Chequeo": nombre, "Vu [kN]": x["Vu"], "phiVc [kN]": x["phiVc"], "Vu/phiVc": x["relacion"],
                        "Combinación": x["combinacion"], "Cumple": si_no(x["cumple"])}

            pc, pp = dado.punzonamiento_columna, dado.punzonamiento_pilote
            filas_v = []
            if pc["aplica"]:
                filas_v.append(fila_cortante(f"Punzonamiento de la columna (b0 = {pc['b0']:.2f} m)", pc))
            if pp is not None:
                filas_v.append(fila_cortante(f"Punzonamiento del pilote {pp['pilote']}, {pp['posicion']} "
                                             f"(b0 = {pp['b0']:.2f} m)", pp))
            filas_v.append(fila_cortante("Cortante en una dirección, sección paralela a y", dado.cortante_x))
            filas_v.append(fila_cortante("Cortante en una dirección, sección paralela a x", dado.cortante_y))
            mostrar_tabla(filas_v, {"Vu [kN]": 1, "phiVc [kN]": 1, "Vu/phiVc": 2})
            if not pc["aplica"]:
                st.caption("El perímetro crítico de la columna sale del dado: no hay punzonamiento de la columna.")
            st.caption("Cada pilote cuenta según la posición de su centro respecto a la sección crítica: completo si "
                       "está a dp/2 o más por fuera, nada si está a dp/2 o más por dentro y lineal en medio (C.15.5.4).")
            filas_f = []
            for nombre, fl, rf in (("Barras paralelas a x", dado.flexion_x, dado.refuerzo_x),
                                   ("Barras paralelas a y", dado.flexion_y, dado.refuerzo_y)):
                filas_f.append({"Refuerzo inferior": nombre, "Mu [kN·m]": fl["Mu"], "As de diseño [mm²]": fl["As"],
                                "Barras": f"{rf['n']} barras {rf['barra']} cada {rf['s'] * 100:.0f} cm",
                                "As colocado [mm²]": rf["As_prov"]})
            mostrar_tabla(filas_f, {"Mu [kN·m]": 1, "As de diseño [mm²]": 0, "As colocado [mm²]": 0})
            if dado.banda:
                bd = dado.banda
                st.caption(f"Dado rectangular: {bd['fraccion']:.0%} de las barras de la luz corta en la franja central "
                           f"de {bd['ancho_banda']:.2f} m (C.15.4.4.2).")
            if dado.anclaje_pilote:
                an = dado.anclaje_pilote
                st.caption(f"Anclaje del refuerzo del pilote ({an['barra']}) en el dado (C.15.11.2): disponible "
                           f"{an['disponible']:.2f} m, ld = {an['ld']:.2f} m, ldh = {an['ldh']:.2f} m: {an['tipo']}.")
            st.markdown("**Despiece y cantidades**")
            mostrar_tabla([{"Marca": x["marca"], "Cantidad": x["cantidad"], "Barra": x["barra"],
                            "Longitud [m]": x["longitud"], "Forma": x["forma"], "Peso [kg]": x["peso"]}
                           for x in dado.despiece], {"Longitud [m]": 2, "Peso [kg]": 1})
            k = st.columns(3)
            k[0].metric("Acero [kg]", f"{dado.cantidades['acero_kg']:.1f}")
            k[1].metric("Concreto [m³]", f"{dado.cantidades['concreto_m3']:.2f}")
            k[2].metric("Cuantía [kg/m³]", f"{dado.cantidades['cuantia_kg_m3']:.1f}")
            for aviso in dado.avisos:
                if aviso.startswith(("Pendiente", "Hay pilotes a menos")):
                    st.info(aviso)
                else:
                    st.warning(aviso)

        elif f.activo == "diseno_pilote":
            encabezado("Diseño estructural del pilote", "dado_pilotes")
            est = c.est
            if est is None:
                st.error(f"Pilote: {c.error_pilote}")
                st.stop()
            rf, e = est.refuerzo, est.estribos
            m = st.columns(4)
            m[0].metric("Refuerzo longitudinal", f"{rf['n']} barras {rf['barra']}",
                        help=f"As = {rf['As_prov']:.0f} mm², cuantía {rf['rho']:.4f} (mínima {est.rho_min:.4f})")
            m[1].metric("Longitud armada", f"{est.longitud_refuerzo:.2f} m", help="Desde la cabeza del pilote.")
            m[2].metric("Estribos en la cabeza", f"{e['barra']} c/ {e['s_cabeza'] * 1000:.0f} mm",
                        help=f"En los {e['zona_cabeza']:.2f} m superiores; cada {e['s_resto'] * 1000:.0f} mm (16 db) en "
                             "el resto de la zona armada.")
            m[3].metric("Estado", "Cumple" if est.cumple else "No cumple")
            mostrar_tabla([{"Norma": x["norma"], "Chequeo": x["descripcion"], "Valor": x["valor"], "Límite": x["limite"],
                            "Unidad": x["unidad"], "Cumple": si_no(x["cumple"])} for x in est.chequeos],
                          {"Valor": 1, "Límite": 1})
            st.caption(f"Con las cargas del pilote más exigido de la tabla de cargas. Referencia: phi Pn,max = "
                       f"{est.phiPn_max:,.0f} kN como columna corta con estribos (C.10.3.6.2).")
            for aviso in est.avisos:
                if aviso.startswith("Hay levantamiento"):
                    st.warning(aviso)
                else:
                    st.info(aviso)

        else:
            encabezado("Memoria de cálculo", "grupos_pilotes")
            f.memoria("\n\n".join(lineas_memoria(c, calcular_asentamiento(c))), "Memoria de cálculo del grupo de pilotes")
