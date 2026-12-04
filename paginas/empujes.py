"""Módulo de empujes de tierras: diagrama de presiones de Rankine sobre un
perfil de suelo y calculadora de coeficientes (Rankine, Coulomb,
Mononobe-Okabe).

La página usa el marco de cuadros y etapas de flujo_app.py: la geometría,
los suelos y la configuración son comunes; el agua y la sobrecarga son de
cada etapa, para comparar, por ejemplo, el relleno seco y con nivel freático."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.empujes import (empuje_mononobe_okabe, empuje_rankine, k_reposo, ka_coulomb, ka_rankine,
                                     kae_mononobe_okabe, kp_rankine, presion_lateral)
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import COLORES_ESTRATOS, config_estratos, estratos_desde_tabla, mostrar_tabla

encabezado("Empujes de tierras", "empujes", nivel="title")

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("geometria", "Geometría", ":material/straighten:", 1),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 2),
    Cuadro("agua", "Agua", ":material/water_drop:", 3),
    Cuadro("sobrecarga", "Sobrecarga", ":material/download:", 3),
    Cuadro("analisis", "Análisis", ":material/bar_chart:", 4),
    Cuadro("coeficientes", "Calculadora de coeficientes", ":material/calculate:", 5),
]

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno granular", 3.0, 18.0, 20.0, 0.0, 32.0],
    ["Arcilla", 4.0, 17.5, 18.5, 15.0, 22.0],
], columns=["Nombre", "Espesor [m]", "gamma [kN/m3]", "gamma_sat [kN/m3]", "c [kPa]", "phi [°]"])

ESTADOS = ["activo", "pasivo"]
PUNTOS_TABLA = ["En las fronteras", "En las fronteras y cada 0.5 m"]
CONFIGURACION = [
    Opcion("estado", "Estado de presión", st.selectbox, {
        "help": "Activo: el muro se aleja del suelo. Pasivo: el muro empuja el suelo."}, (ESTADOS,)),
    Opcion("puntos_tabla", "Puntos de la tabla de presiones", st.selectbox, {
        "help": "Profundidades en las que la tabla del análisis muestra las presiones."}, (PUNTOS_TABLA,)),
]

f = Flujo(
    "empujes", CUADROS,
    comun={"estado": "activo", "puntos_tabla": PUNTOS_TABLA[0],
           "H": 6.0, "estratos": ESTRATOS_INICIALES,
           "phi_c": 30.0, "delta_c": 20.0, "theta_c": 0.0, "alfa_c": 0.0, "gamma_c": 18.0, "H_c": 6.0,
           "kh_c": 0.20, "kv_c": 0.0},
    etapa={"hay_nf": True, "nf": 4.0, "q": 10.0},
)

# ---------------------------------------------------------------------------
# Cuadros de entrada (solo se dibuja el activo)
# ---------------------------------------------------------------------------
with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "empujes")
        f.cuadro_configuracion(CONFIGURACION, "Teoría de presión: **Rankine** sobre el perfil (muro vertical "
                                              "liso, estratos horizontales), sin tracción en el estado activo.")

    elif f.activo == "geometria":
        encabezado("Geometría", "empujes")
        f.widget(st.number_input, "H", "Altura del muro H [m]", min_value=0.5, max_value=30.0, step=0.5,
                 help="Altura sobre la que se integra el diagrama, desde la superficie del relleno. El "
                      "perfil debe llegar al menos hasta H.")
        f.nota_etapa("H")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("Estratos horizontales detrás del muro. gamma_sat se usa bajo el nivel freático; si "
                   "queda vacío se usa gamma.")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))
        f.nota_etapa("estratos")

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático", help="Si no se marca, se supone profundo."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0,
                     max_value=50.0, step=0.5,
                     help="Desde la superficie del relleno. Bajo el nivel freático se usa el esfuerzo "
                          "efectivo y se suma la presión del agua.")
        f.nota_etapa("nf")

    elif f.activo == "sobrecarga":
        encabezado("Sobrecarga", "empujes")
        f.widget(st.number_input, "q", "Sobrecarga q [kPa]", min_value=0.0, max_value=200.0, step=1.0,
                 help="Carga uniforme e infinita sobre la superficie del relleno.")
        f.nota_etapa("q")

    elif f.activo == "coeficientes":
        encabezado("Calculadora de coeficientes", "empujes")
        st.caption("Independiente del perfil: un relleno homogéneo con fricción muro-suelo e inclinaciones.")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            f.widget(st.number_input, "phi_c", "phi [°]", min_value=10.0, max_value=45.0, step=1.0,
                     help="Ángulo de fricción del relleno.")
            f.widget(st.number_input, "gamma_c", "gamma [kN/m3]", min_value=10.0, max_value=25.0, step=0.5)
        with c2:
            f.widget(st.number_input, "delta_c", "delta [°]", min_value=0.0, max_value=45.0, step=1.0,
                     help="Fricción muro-suelo (Coulomb y Mononobe-Okabe). Usual: 1/2 a 2/3 de phi.")
            f.widget(st.number_input, "H_c", "H [m]", min_value=0.5, max_value=30.0, step=0.5)
        with c3:
            f.widget(st.number_input, "theta_c", "theta [°]", min_value=-30.0, max_value=45.0, step=1.0,
                     help="Inclinación de la cara trasera del muro respecto a la vertical; positiva si el "
                          "muro se ensancha hacia abajo del lado del relleno.")
            f.widget(st.number_input, "kh_c", "kh", min_value=0.0, max_value=0.6, step=0.01,
                     help="Coeficiente sísmico horizontal.")
        with c4:
            f.widget(st.number_input, "alfa_c", "alpha [°]", min_value=0.0, max_value=40.0, step=1.0,
                     help="Inclinación del relleno.")
            f.widget(st.number_input, "kv_c", "kv", min_value=-0.3, max_value=0.3, step=0.01,
                     help="Coeficiente sísmico vertical.")
        phi, delta, theta, alfa = (f.valor(n) for n in ("phi_c", "delta_c", "theta_c", "alfa_c"))
        gam, Hc, khc, kvc = (f.valor(n) for n in ("gamma_c", "H_c", "kh_c", "kv_c"))
        try:
            mo = empuje_mononobe_okabe(gam, Hc, phi, khc, kvc, delta, theta, alfa)
            filas = [
                ("K0 (reposo, Jaky)", k_reposo(phi), "Relleno horizontal, normalmente consolidado."),
                ("Ka Rankine", ka_rankine(phi, alfa) if alfa < phi else float("nan"), "Muro vertical sin fricción."),
                ("Kp Rankine", kp_rankine(phi, alfa) if alfa < phi else float("nan"), "Muro vertical sin fricción."),
                ("Ka Coulomb", ka_coulomb(phi, delta, theta, alfa), "Con delta, theta y alpha."),
                ("KAE Mononobe-Okabe", kae_mononobe_okabe(phi, khc, kvc, delta, theta, alfa), "Con sismo kh, kv."),
            ]
            mostrar_tabla([{"Coeficiente": n, "Valor": v, "Nota": t} for n, v, t in filas], {"Valor": 4})
            st.write(f"Con gamma = {gam:g} kN/m³ y H = {Hc:g} m: Pa (Coulomb) = {mo['Pa']:.1f} kN/m a H/3; "
                     f"PAE = {mo['PAE']:.1f} kN/m; incremento sísmico dPAE = {mo['dPAE']:.1f} kN/m a 0.6 H.")
        except ValueError as e:
            st.error(str(e))


# ---------------------------------------------------------------------------
# Cálculo de una etapa
# ---------------------------------------------------------------------------
def calcular(i: int):
    """Perfil, empuje y puntos del diagrama de la etapa i. Lanza ValueError si
    los datos no sirven."""
    H, tipo = f.valor("H"), f.valor("estado")
    q = f.valor("q", i)
    nf = f.valor("nf", i) if f.valor("hay_nf", i) else None
    perfil = PerfilSuelo(estratos_desde_tabla(f.valor("estratos")), nivel_freatico=nf)
    r = empuje_rankine(perfil, H, tipo, q)
    # puntos a cada lado de las fronteras para mostrar los saltos
    cortes, z = {0.0, H}, 0.0
    for e in perfil.estratos:
        z += e.espesor
        if z < H:
            cortes.add(z)
    if nf is not None and 0 < nf < H:
        cortes.add(nf)
    zs = []
    for z1, z2 in zip(sorted(cortes)[:-1], sorted(cortes)[1:]):
        zs += [z1 + 1e-6 + (z2 - z1 - 2e-6) * k / 20 for k in range(21)]
    filas = [presion_lateral(perfil, z, tipo, q) for z in zs]
    return perfil, r, cortes, zs, filas, nf, q


try:
    perfil, r, cortes, zs, filas, nf, q = calcular(f.etapa)
    error = None
except ValueError as e:
    error = str(e)


# ---------------------------------------------------------------------------
# Dibujo del modelo (siempre visible)
# ---------------------------------------------------------------------------
def dibujar_modelo():
    H = f.valor("H")
    estratos = estratos_desde_tabla(f.valor("estratos"))
    q_dib = f.valor("q")
    nf_dib = f.valor("nf") if f.valor("hay_nf") else None
    # se dibuja hasta un poco más abajo de la base del muro (no todo el perfil),
    # con el ancho que llena la proporción de la figura, para que el tamaño no cambie
    s = H / 6  # escala de los detalles (muro, flechas, cotas): el dibujo se ve igual con cualquier H
    fondo = min(max(H, sum(e.espesor for e in estratos)), 1.5 * H) + 0.05 * H
    arriba = 1.3 * s
    ancho = (10 / 2.9) * (fondo + arriba) / 1.6

    fig, ax = plt.subplots(figsize=(10, 2.9))
    z = 0.0
    for k, e in enumerate(estratos):
        if z >= fondo:
            break
        alto = min(e.espesor, fondo - z)
        ax.add_patch(Rectangle((0, -z - alto), ancho, alto, color=COLORES_ESTRATOS[k % len(COLORES_ESTRATOS)],
                               ec="0.5", lw=0.5))
        ax.text(ancho * 0.98, -z - alto / 2, e.nombre or f"Estrato {k + 1}", ha="right", va="center", fontsize=7)
        z += e.espesor
    # muro y suelo al frente, a la altura de la base del muro
    ax.add_patch(Rectangle((-0.35 * s, -H), 0.35 * s, H + 0.2 * s, color="0.75", ec="0.2", lw=1))
    ax.add_patch(Rectangle((-ancho * 0.6, -fondo), ancho * 0.6 - 0.35 * s, fondo - H, color=COLORES_ESTRATOS[0],
                           ec="0.5", lw=0.5, alpha=0.6))
    if nf_dib is not None and nf_dib < fondo:
        ax.plot([0, ancho], [-nf_dib, -nf_dib], color="tab:blue", ls="--", lw=1)
        ax.plot(ancho * 0.85, -nf_dib + 0.15 * s, marker="v", color="tab:blue", ms=6)
    if q_dib > 0:
        for x in [ancho * k / 10 for k in range(1, 10)]:
            ax.annotate("", (x, 0.02 * s), (x, 0.5 * s),
                        arrowprops={"arrowstyle": "->", "color": "tab:purple", "lw": 1})
        ax.text(ancho * 0.5, 0.6 * s, f"q = {q_dib:g} kPa", ha="center", va="bottom", fontsize=7,
                color="tab:purple")
    # cota de H
    ax.annotate("", (-0.8 * s, 0), (-0.8 * s, -H), arrowprops={"arrowstyle": "<->", "color": "tab:green", "lw": 1})
    ax.text(-0.9 * s, -H / 2, f"H = {H:g} m", ha="right", va="center", fontsize=7, color="tab:green")
    # en el análisis, el diagrama de presiones sobre el muro
    if error is None and f.activo == "analisis":
        escala = 0.8 * H / max(max(p["total"] for p in filas), 1e-6)
        ax.fill_betweenx([-z for z in zs], 0, [p["total"] * escala for p in filas], color="tab:red", alpha=0.35)
        ax.plot([p["total"] * escala for p in filas], [-z for z in zs], color="tab:red", lw=1.2)
    ax.set_xlim(-ancho * 0.6, ancho)
    ax.set_ylim(-fondo, arriba)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    st.pyplot(fig)
    plt.close(fig)


with f.dibujo:
    try:
        dibujar_modelo()
    except ValueError as e:
        st.warning(f"No se puede dibujar el modelo: {e}")
    st.caption(f"Etapa {f.etapa + 1} de {f.n_etapas}. Estado {f.valor('estado')}.")


# ---------------------------------------------------------------------------
# Cuadro de análisis
# ---------------------------------------------------------------------------
if f.activo == "analisis":
    with f.cuadro:
        encabezado(f"Análisis de la etapa {f.etapa + 1}", "empujes")
        if error is not None:
            st.error(error)
            st.stop()
        H, tipo = f.valor("H"), f.valor("estado")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Empuje total P [kN/m]", f"{r['P']:.1f}")
        m2.metric("Del suelo (efectivo) [kN/m]", f"{r['P_suelo']:.1f}")
        m3.metric("Del agua [kN/m]", f"{r['P_agua']:.1f}")
        m4.metric("Altura de la resultante [m]", f"{r['y']:.2f}", "sobre la base del muro",
                  delta_color="off", delta_arrow="off")

        izq, der = st.columns([3, 2])
        with izq:
            fig, ax = plt.subplots(figsize=(7, 5.5))
            ax.plot([p["sigma_h_ef"] for p in filas], zs, color="tab:red", lw=2, label="sigma'h (suelo)")
            ax.plot([p["u"] for p in filas], zs, color="tab:blue", label="u (agua)")
            ax.plot([p["total"] for p in filas], zs, color="0.2", ls="--", label="total")
            ax.fill_betweenx(zs, 0, [p["total"] for p in filas], color="tab:red", alpha=0.1)
            ax.axhline(H - r["y"], color="0.4", lw=0.8, ls=":")
            ax.text(0, H - r["y"], f"  resultante P = {r['P']:.1f} kN/m", va="bottom", fontsize=8)
            if nf is not None and nf < H:
                ax.axhline(nf, color="tab:blue", lw=0.8, ls="--")
            ax.set_ylim(H, 0)
            ax.set_xlim(left=0)
            ax.set_xlabel("Presión lateral [kPa]")
            ax.set_ylabel("Profundidad z [m]")
            ax.grid(alpha=0.3)
            ax.legend(loc="lower right", fontsize=8)
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
        with der:
            puntos = set(cortes)
            if f.valor("puntos_tabla") == PUNTOS_TABLA[1]:
                puntos |= {k * 0.5 for k in range(1, int(H / 0.5) + 1) if k * 0.5 < H}
            mostrar_tabla([{
                "z [m]": z, "K": p["K"], "sigma'h [kPa]": p["sigma_h_ef"], "u [kPa]": p["u"],
                "Total [kPa]": p["total"],
            } for z in sorted(puntos) for p in [presion_lateral(perfil, min(max(z, 1e-6), H - 1e-6), tipo, q)]],
                {"K": 4})
            st.caption("Valores tomados justo dentro de cada tramo. En el estado activo la presión efectiva "
                       "no baja de cero: no se considera tracción.")

        if f.n_etapas > 1:
            encabezado("Comparación de etapas", "empujes", nivel="markdown")
            filas_etapas = []
            for i in range(f.n_etapas):
                try:
                    _, ri, *_ = calcular(i)
                    fila = {"P [kN/m]": ri["P"], "Suelo [kN/m]": ri["P_suelo"], "Agua [kN/m]": ri["P_agua"],
                            "y [m]": ri["y"]}
                except ValueError as e:
                    fila = {"Nota": str(e)}
                nf_i = f"{f.valor('nf', i):g} m" if f.valor("hay_nf", i) else "profundo"
                filas_etapas.append({"Etapa": i + 1, "NF": nf_i, "q [kPa]": f.valor("q", i), **fila})
            mostrar_tabla(filas_etapas)
