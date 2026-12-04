"""Módulo de pantallas: tablestaca en arena, en voladizo o anclada con soporte
libre (Das, cap. 9), con el marco de cuadros de flujo_app.py (sin etapas)."""

import matplotlib.pyplot as plt
import streamlit as st

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.pantallas import Tablestaca, analizar_tablestaca

encabezado("Pantallas (tablestacas)", "pantallas", nivel="title")

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("geometria", "Geometría", ":material/straighten:", 1),
    Cuadro("suelo", "Suelo", ":material/layers:", 2),
    Cuadro("agua", "Agua", ":material/water_drop:", 2),
    Cuadro("ancla", "Ancla", ":material/anchor:", 3),
    Cuadro("analisis", "Análisis", ":material/bar_chart:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]
CONFIGURACION = [
    Opcion("FS_Kp", "Factor de seguridad sobre Kp", st.number_input, {
        "min_value": 1.0, "max_value": 2.5, "step": 0.1,
        "help": "Kp de diseño = Kp / FS. Das sugiere 1.5 a 2; si se usa, no hace falta aumentar la "
                "profundidad teórica."}),
    Opcion("aumento", "Aumento de la profundidad teórica [%]", st.number_input, {
        "min_value": 0.0, "max_value": 60.0, "step": 5.0,
        "help": "Das: 20 a 30 % en voladizo y 30 a 40 % en pantallas ancladas (con FS sobre Kp = 1)."}),
    Opcion("sigma_adm", "Esfuerzo admisible del acero [MPa]", st.number_input, {
        "min_value": 50.0, "max_value": 400.0, "step": 5.0,
        "help": "Para el módulo de sección requerido S = Mmax / sigma_adm."}),
]

f = Flujo("pantallas", CUADROS, comun={
    "FS_Kp": 1.0, "aumento": 30.0, "sigma_adm": 172.0,
    "H": 5.0, "gamma": 15.9, "gamma_sat": 19.33, "phi": 32.0, "hay_nf": True, "nf": 2.0,
    "anclada": False, "l1": 1.0,
})

with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "pantallas")
        f.cuadro_configuracion(CONFIGURACION, "Método del diagrama de presión neta de Das (cap. 9), arena con "
                                              "Rankine; anclada: soporte libre.")

    elif f.activo == "geometria":
        encabezado("Geometría", "pantallas")
        f.widget(st.number_input, "H", "Altura libre L1 + L2 [m]", min_value=1.0, max_value=20.0, step=0.5,
                 help="Desde la corona de la pantalla hasta el fondo de la excavación (nivel de dragado).")

    elif f.activo == "suelo":
        encabezado("Suelo", "pantallas")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "gamma", "gamma [kN/m3]", min_value=10.0, max_value=25.0, step=0.1,
                 help="Peso unitario sobre el nivel freático.")
        f.widget(c2.number_input, "gamma_sat", "gamma_sat [kN/m3]", min_value=10.0, max_value=25.0, step=0.1,
                 help="Peso unitario saturado, bajo el nivel freático.")
        f.widget(c3.number_input, "phi", "phi' [°]", min_value=20.0, max_value=45.0, step=0.5,
                 help="Arena (c' = 0), la misma arriba y abajo del fondo de la excavación.")

    elif f.activo == "agua":
        encabezado("Agua", "pantallas")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático",
                    help="Al mismo nivel a los dos lados de la pantalla: su presión se cancela."):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático L1 [m]", min_value=0.0,
                     max_value=20.0, step=0.5, help="Desde la corona; debe estar sobre el fondo de la excavación.")

    elif f.activo == "ancla":
        encabezado("Ancla", "pantallas")
        if f.widget(st.checkbox, "anclada", "Pantalla anclada (soporte libre)",
                    help="Sin marcar: pantalla en voladizo."):
            f.widget(st.number_input, "l1", "Profundidad del ancla l1 [m]", min_value=0.0, max_value=20.0,
                     step=0.25, help="Desde la corona; debe estar sobre el nivel freático.")

# ---------------------------------------------------------------------------
d = f.datos()
error = r = None
try:
    L1 = d.nf if d.hay_nf else d.H
    if d.hay_nf and L1 > d.H:
        raise ValueError("El nivel freático está debajo del fondo de la excavación: desmarque el nivel "
                         "freático o súbalo.")
    t = Tablestaca(L1, d.H - L1, d.gamma, d.phi, d.gamma_sat if d.hay_nf else None,
                   ancla=d.l1 if d.anclada else None, FS_Kp=d.FS_Kp, aumento=d.aumento / 100,
                   nivel_freatico=d.hay_nf, sigma_adm=d.sigma_adm * 1000)
    r = analizar_tablestaca(t)
except ValueError as e:
    error = str(e)

with f.dibujo:
    if error is None:
        fondo = d.H + r.D
        fig, (a0, a1) = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True, gridspec_kw={"width_ratios": [1, 2]})
        a0.fill_between([0, 1], -fondo, 0, color="#d8c08c", alpha=0.6)
        a0.fill_between([-1, 0], -fondo, -d.H, color="#d8c08c", alpha=0.6)
        a0.plot([0, 0], [0, -fondo], color="0.2", lw=3)
        if d.hay_nf:
            a0.axhline(-L1, color="tab:blue", ls=":", lw=1)
        if d.anclada:
            a0.annotate("", xy=(0, -d.l1), xytext=(0.9, -d.l1),
                        arrowprops={"arrowstyle": "<-", "color": "tab:red"})
        a0.axhline(-(d.H + r.D_teorica), color="0.4", ls="--", lw=0.8)
        a0.set_xlim(-1, 1)
        a0.set_xticks([])
        a0.set_ylabel("Elevación desde la corona [m]", fontsize=8)
        zs, ps = zip(*r.diagrama)
        a1.fill_betweenx([-z for z in zs], ps, 0, color="tab:orange", alpha=0.4)
        a1.plot(ps, [-z for z in zs], color="tab:orange")
        a1.axvline(0, color="0.3", lw=0.8)
        a1.axhline(-d.H, color="0.5", lw=0.8)
        a1.set_xlabel("Presión neta [kPa] (+: hacia la excavación)", fontsize=8)
        for ax in (a0, a1):
            ax.tick_params(labelsize=7)
        a1.grid(alpha=0.3)
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar la pantalla: {error}")

if f.activo in ("analisis", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        if f.activo == "analisis":
            encabezado("Análisis", "pantallas")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("D teórica [m]", f"{r.D_teorica:.2f}")
            c2.metric("D de diseño [m]", f"{r.D:.2f}", f"longitud total {r.longitud:.2f} m", delta_color="off")
            c3.metric("Momento máximo [kN·m/m]", f"{r.M_max:.1f}", f"z = {r.z_M_max:.2f} m", delta_color="off")
            if r.F_ancla is not None:
                c4.metric("Fuerza en el ancla [kN/m]", f"{r.F_ancla:.1f}")
            st.write(f"Ka = {r.Ka:.4f}, Kp de diseño = {r.Kp:.4f}; L3 = {r.L3:.3f} m, L4 = {r.L4:.3f} m; "
                     f"P = {r.P:.2f} kN/m. Módulo de sección requerido: **{r.S_requerido * 1e6:.0f} cm³/m**.")
            st.caption("La NSR-10 no fija un procedimiento para tablestacas; este es el de Das. Revise además "
                       "la estabilidad general, el sifonamiento del fondo y el diseño del ancla.")
        else:
            encabezado("Memoria de cálculo", "pantallas")
            f.memoria(r.resumen(), "Memoria de cálculo de la pantalla")
