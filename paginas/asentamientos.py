"""Módulo de asentamientos: incremento de esfuerzo, asentamiento inmediato
(Schmertmann), consolidación primaria y su evolución en el tiempo bajo una
cimentación rectangular, con el marco de cuadros de flujo_app.py (sin etapas)."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Rectangle

from ayuda_app import encabezado
from flujo_app import Cuadro, Flujo, Opcion
from geotecnia_nsr10.asentamientos import (asentamiento_consolidacion, asentamiento_en_el_tiempo,
                                           asentamiento_schmertmann, incremento_2a1, incremento_boussinesq)
from geotecnia_nsr10.suelo import PerfilSuelo
from utilidades_app import COLUMNAS, config_estratos, dibujar_estratos, estratos_desde_tabla, mostrar_tabla

encabezado("Asentamientos de cimentaciones superficiales", "asentamientos", nivel="title")

ESTRATOS_INICIALES = pd.DataFrame([
    ["Relleno", 1.5, 17.0, None, 0.0, 28.0, 10000.0, None, None, None, None, None],
    ["Arena media", 4.0, 18.0, 20.0, 0.0, 32.0, 30000.0, None, None, None, None, None],
    ["Arcilla blanda", 4.0, 16.5, 17.5, 30.0, 0.0, 6000.0, 0.25, 0.04, 0.90, 1.0, 2.0],
    ["Arena densa", 8.0, 19.0, 20.5, 0.0, 36.0, 60000.0, None, None, None, None, None],
], columns=list(COLUMNAS))

CUADROS = [
    Cuadro("proyecto", "Proyecto", ":material/description:", 0),
    Cuadro("configuracion", "Configuración", ":material/settings:", 0),
    Cuadro("perfil", "Perfil y suelos", ":material/layers:", 1),
    Cuadro("agua", "Agua", ":material/water_drop:", 1),
    Cuadro("cimentacion", "Cimentación", ":material/foundation:", 2),
    Cuadro("carga", "Carga", ":material/download:", 3),
    Cuadro("esfuerzos", "Incremento de esfuerzo", ":material/stacked_line_chart:", 4),
    Cuadro("asentamiento", "Asentamiento", ":material/south:", 4),
    Cuadro("tiempo", "Asentamiento en el tiempo", ":material/schedule:", 4),
    Cuadro("memoria", "Memoria de cálculo", ":material/article:", 5),
]
CONFIGURACION = [
    Opcion("t_fluencia", "Tiempo para la fluencia de Schmertmann [años]", st.number_input, {
        "min_value": 0.1, "max_value": 100.0, "step": 0.5,
        "help": "Factor C2 = 1 + 0.2 log10(t / 0.1). Con 0.1 años no se considera la fluencia."}),
    Opcion("subcapa", "Espesor de las subcapas de consolidación [m]", st.number_input, {
        "min_value": 0.1, "max_value": 5.0, "step": 0.1,
        "help": "Cada estrato con Cc se divide en subcapas; el esfuerzo se calcula en el centro de cada una."}),
    Opcion("lim_inf", "Límite de la zona de influencia (fracción de sigma'0)", st.number_input, {
        "min_value": 0.0, "max_value": 0.5, "step": 0.05,
        "help": "La consolidación solo cuenta hasta la primera profundidad donde el incremento de esfuerzo es "
                "menor que esta fracción del esfuerzo efectivo inicial (es usual 0.10 o 0.20). Con 0 se integra "
                "todo el perfil."}),
    Opcion("drenaje_doble", "Drenaje por ambas caras", st.checkbox, {
        "help": "Sí: Hdr = H/2 (arena arriba y abajo). No: Hdr = H (base impermeable o roca)."}),
    Opcion("s_max", "Asentamiento total admisible [mm]", st.number_input, {
        "min_value": 5.0, "max_value": 300.0, "step": 5.0,
        "help": "Lo fija el diseñador según la estructura. La NSR-10 (H.4.9.2) limita el asentamiento total "
                "calculado a 20 años a 300 mm en construcciones aisladas y a 150 mm en las colindantes."}),
]

f = Flujo("asentamientos", CUADROS, comun={
    "t_fluencia": 0.1, "subcapa": 0.5, "lim_inf": 0.0, "drenaje_doble": True, "s_max": 50.0,
    "estratos": ESTRATOS_INICIALES, "hay_nf": True, "nf": 2.5,
    "B": 2.5, "L": 2.5, "Df": 1.5, "q": 150.0, "t_max": 10.0,
})

with f.cuadro:
    if f.activo == "proyecto":
        encabezado("Proyecto", "uso")
        f.cuadro_proyecto()

    elif f.activo == "configuracion":
        encabezado("Configuración", "asentamientos")
        f.cuadro_configuracion(CONFIGURACION, "Incremento de esfuerzo con Boussinesq integrado (Newmark), "
                                              "asentamiento inmediato de Schmertmann (1978) y consolidación "
                                              "primaria de Terzaghi.")

    elif f.activo == "perfil":
        encabezado("Perfil y suelos", "perfil")
        st.caption("E: estratos dentro de la zona de influencia de Schmertmann (2B a 4B bajo la base). Cc y e0 "
                   "(y Cr si OCR > 1): estratos compresibles. cv: para el asentamiento en el tiempo.")
        f.tabla("estratos", num_rows="dynamic", hide_index=True, width="stretch",
                column_config=config_estratos(ESTRATOS_INICIALES))

    elif f.activo == "agua":
        encabezado("Agua", "perfil")
        if f.widget(st.checkbox, "hay_nf", "Hay nivel freático"):
            f.widget(st.number_input, "nf", "Profundidad del nivel freático [m]", min_value=0.0, max_value=50.0,
                     step=0.5)

    elif f.activo == "cimentacion":
        encabezado("Cimentación", "asentamientos")
        c1, c2, c3 = st.columns(3)
        f.widget(c1.number_input, "B", "B [m]", min_value=0.3, max_value=50.0, step=0.1,
                 help="Lado menor de la cimentación. Con L/B >= 10 se trata como corrida.")
        f.widget(c2.number_input, "L", "L [m]", min_value=0.3, max_value=500.0, step=0.1)
        f.widget(c3.number_input, "Df", "Profundidad de desplante Df [m]", min_value=0.0, max_value=20.0,
                 step=0.1)

    elif f.activo == "carga":
        encabezado("Carga", "asentamientos")
        f.widget(st.number_input, "q", "Presión bruta en la base q [kPa]", min_value=0.0, max_value=5000.0,
                 step=10.0, help="Presión de servicio de contacto: cargas permanentes y la parte de la viva que "
                                 "actúa de forma sostenida, más el peso de la cimentación y del relleno, sobre "
                                 "B·L. Los métodos usan la presión neta q - sigma(Df).")

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
d = f.datos()
nf = d.nf if d.hay_nf else None
B, L = min(d.B, d.L), max(d.B, d.L)
error = None
avisos = []
Se = cons = None
try:
    perfil = PerfilSuelo(estratos_desde_tabla(d.estratos), nivel_freatico=nf)
    if d.Df >= perfil.profundidad_total:
        raise ValueError("La base de la cimentación queda por debajo del perfil: alargue el último estrato.")
    dq = d.q - perfil.esfuerzo_total(d.Df)
    try:
        Se = asentamiento_schmertmann(perfil, B, L, d.Df, d.q, t_anios=d.t_fluencia)
    except ValueError as e:
        avisos.append(f"Asentamiento inmediato no calculado: {e}.")
    if any(e.Cc is not None for e in perfil.estratos):
        cons = asentamiento_consolidacion(perfil, B, L, d.Df, d.q, espesor_subcapa=d.subcapa,
                                          limite_influencia=d.lim_inf or None)
except ValueError as e:
    error = str(e)

if error is None:
    s_inm = Se["Se"] if Se else 0.0
    s_cons = cons["Sc"] if cons else 0.0
    s_total = s_inm + s_cons
    cumple = s_total * 1000 <= d.s_max
    fondo = perfil.profundidad_total
    zs = [d.Df + (fondo - d.Df) * i / 60 for i in range(1, 61)]
    perfil_ds = [(z, incremento_boussinesq(dq, B, L, z - d.Df) if dq > 0 else 0.0,
                  incremento_2a1(dq, B, L, z - d.Df) if dq > 0 else 0.0, perfil.esfuerzo_efectivo(z)) for z in zs]

# ---------------------------------------------------------------------------
# Dibujo: perfil, cimentación e incremento de esfuerzo bajo el centro
# ---------------------------------------------------------------------------
with f.dibujo:
    if error is None:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [2, 3]})
        ancho = max(3 * B, 6.0)
        dibujar_estratos(a1, perfil.estratos, -ancho / 2, ancho / 2, fondo, nf)
        a1.add_patch(Rectangle((-B / 2, -d.Df), B, 0.3 if d.Df > 0.3 else 0.15, color="0.55", ec="0.2"))
        a1.plot([-B / 2, -B / 2], [0, -d.Df], color="0.2", lw=0.8)
        a1.plot([B / 2, B / 2], [0, -d.Df], color="0.2", lw=0.8)
        for k in range(5):
            x = -B / 2 + B * k / 4
            a1.annotate("", (x, -d.Df), (x, -d.Df + 0.8), arrowprops={"arrowstyle": "->", "color": "tab:red"})
        a1.set_xlim(-ancho / 2, ancho / 2)
        a1.set_ylim(-fondo, 1)
        a1.set_aspect("auto")
        a1.set_ylabel("z [m]", fontsize=8)
        a1.tick_params(labelsize=7)
        a2.plot([x[1] for x in perfil_ds], [-x[0] for x in perfil_ds], color="tab:red", label="Boussinesq (centro)")
        a2.plot([x[2] for x in perfil_ds], [-x[0] for x in perfil_ds], color="tab:orange", ls="--", label="2:1")
        a2.plot([0.1 * x[3] for x in perfil_ds], [-x[0] for x in perfil_ds], color="0.5", ls=":",
                label="0.1 sigma'v")
        a2.set_ylim(-fondo, 1)
        a2.set_xlabel("Incremento de esfuerzo [kPa]", fontsize=8)
        a2.tick_params(labelsize=7)
        a2.grid(alpha=0.3)
        a2.legend(fontsize=7, loc="lower right")
        fig.tight_layout(pad=0.3)
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.warning(f"No se puede dibujar el modelo: {error}")


def curva_tiempo(t_max: float, n: int = 60):
    """Asentamiento total con el tiempo: inmediato más consolidación S(t)."""
    ts = [t_max * (i / n) ** 2 for i in range(n + 1)]
    return ts, [s_inm + asentamiento_en_el_tiempo(perfil, cons, d.Df, t, d.drenaje_doble)["S"] for t in ts]


def lineas_memoria() -> list[str]:
    lineas = [f"Cimentación {B:.2f} x {L:.2f} m, Df = {d.Df:.2f} m, q = {d.q:.1f} kPa, "
              f"presión neta dq = {dq:.1f} kPa", ""]
    if Se:
        lineas += ["Asentamiento inmediato (Schmertmann, 1978)",
                   f"  C1 = {Se['C1']:.3f}, C2 = {Se['C2']:.3f}, Izp = {Se['Izp']:.3f}, "
                   f"influencia hasta z = {Se['z_influencia']:.2f} m" if Se["C1"] else "  dq <= 0",
                   f"  Se = {s_inm * 1000:.1f} mm", ""]
    if cons:
        lineas.append("Consolidación primaria (Terzaghi), Boussinesq bajo el centro")
        for x in cons["filas"]:
            lineas.append(f"  z = {x['z']:6.2f} m  H = {x['H']:.2f}  sigma'0 = {x['sigma0']:7.1f}  "
                          f"dsigma = {x['dsigma']:6.1f}  S = {x['S'] * 1000:6.1f} mm  ({x['estrato']})")
        lineas += [f"  Sc = {s_cons * 1000:.1f} mm", ""]
    lineas.append(f"Asentamiento total = {s_total * 1000:.1f} mm; admisible = {d.s_max:g} mm -> "
                  + ("CUMPLE" if cumple else "NO CUMPLE"))
    return lineas + [f"Aviso: {a}" for a in avisos]


# ---------------------------------------------------------------------------
# Cuadros de resultados
# ---------------------------------------------------------------------------
if f.activo in ("esfuerzos", "asentamiento", "tiempo", "memoria"):
    with f.cuadro:
        if error is not None:
            st.error(error)
            st.stop()
        if f.activo == "esfuerzos":
            encabezado("Incremento de esfuerzo", "asentamientos")
            st.caption("Bajo el centro de la cimentación, con la presión neta. La profundidad de influencia se "
                       "suele tomar donde el incremento baja a 10 % del esfuerzo efectivo (línea punteada).")
            mostrar_tabla([{"z [m]": z, "Boussinesq [kPa]": b, "2:1 [kPa]": m, "sigma'v [kPa]": s,
                            "Boussinesq / sigma'v": b / s if s > 0 else None}
                           for z, b, m, s in perfil_ds[::4]], {"z [m]": 2, "Boussinesq / sigma'v": 3})

        elif f.activo == "asentamiento":
            encabezado("Asentamiento", "asentamientos")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Presión neta [kPa]", f"{dq:.1f}")
            c2.metric("Inmediato [mm]", f"{s_inm * 1000:.1f}" if Se else "—")
            c3.metric("Consolidación [mm]", f"{s_cons * 1000:.1f}" if cons else "—")
            c4.metric("Total [mm]", f"{s_total * 1000:.1f}")
            if cumple:
                st.success(f"El asentamiento total no pasa del admisible ({d.s_max:g} mm).")
            else:
                st.error(f"El asentamiento total ({s_total * 1000:.1f} mm) pasa del admisible ({d.s_max:g} mm).")
            if cons:
                st.markdown("**Consolidación por subcapas**")
                mostrar_tabla([{"z [m]": x["z"], "Estrato": x["estrato"], "H [m]": x["H"],
                                "sigma'0 [kPa]": x["sigma0"], "dsigma [kPa]": x["dsigma"],
                                "sigma'p [kPa]": x["sigma_p"], "S [mm]": x["S"] * 1000,
                                "Cuenta": "sí" if x["influye"] else "no"} for x in cons["filas"]],
                              {"sigma'0 [kPa]": 1, "dsigma [kPa]": 1, "sigma'p [kPa]": 1, "S [mm]": 1})
                if cons["z_influencia"] is not None:
                    st.caption(f"La zona de influencia termina a z = {cons['z_influencia']:.2f} m, donde el "
                               f"incremento de esfuerzo baja de {d.lim_inf:g} sigma'0.")
            else:
                st.caption("No hay estratos con Cc: no se calcula la consolidación.")
            for a in avisos:
                st.warning(a)

        elif f.activo == "tiempo":
            encabezado("Asentamiento en el tiempo", "asentamientos")
            f.widget(st.number_input, "t_max", "Tiempo máximo de la curva [años]", min_value=0.1, max_value=200.0,
                     step=1.0)
            if not cons:
                st.info("No hay estratos con Cc: todo el asentamiento es inmediato.")
                st.stop()
            try:
                ts, ss = curva_tiempo(d.t_max)
                fin = asentamiento_en_el_tiempo(perfil, cons, d.Df, d.t_max, d.drenaje_doble)
            except ValueError as e:
                st.error(f"{e}: escríbalo en la columna cv de la tabla de estratos.")
                st.stop()
            fig, ax = plt.subplots(figsize=(7, 3))
            ax.plot(ts, [s * 1000 for s in ss], color="tab:blue")
            ax.axhline(s_total * 1000, color="0.5", ls=":", lw=1, label="Final")
            ax.axhline(d.s_max, color="tab:red", ls="--", lw=1, label="Admisible")
            ax.invert_yaxis()
            ax.set_xlabel("t [años]", fontsize=8)
            ax.set_ylabel("Asentamiento [mm]", fontsize=8)
            ax.tick_params(labelsize=7)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
            st.markdown(f"**A los {d.t_max:g} años**")
            mostrar_tabla([{"Estrato": x["estrato"], "Sc [mm]": x["Sc"] * 1000, "Hdr [m]": x["Hdr"],
                            "cv [m2/año]": x["cv"], "Tv": x["Tv"], "U [%]": x["U"] * 100,
                            "S(t) [mm]": x["Sc"] * x["U"] * 1000} for x in fin["estratos"]],
                          {"Sc [mm]": 1, "Tv": 3, "U [%]": 1, "S(t) [mm]": 1})

        else:
            encabezado("Memoria de cálculo", "asentamientos")
            f.memoria("\n".join(lineas_memoria()), "Memoria de cálculo de asentamientos")
