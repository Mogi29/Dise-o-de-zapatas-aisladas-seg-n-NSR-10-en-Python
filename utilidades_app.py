"""Utilidades comunes a las páginas de la app de Streamlit."""

import pandas as pd
import streamlit as st

from geotecnia_nsr10.ensayos import perfil_interpretado
from geotecnia_nsr10.pilotes import (CONDICIONES, FS_FUSTE_NSR10, FS_PUNTA_NSR10, METODOS_ARCILLA, METODOS_PUNTA,
                                     Pilote)
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo

# Columnas posibles de una tabla de estratos: (nombre en la tabla, atributo de Estrato).
# Cada página usa solo las que necesita.
COLUMNAS = {
    "Nombre": "nombre",
    "Espesor [m]": "espesor",
    "gamma [kN/m3]": "gamma",
    "gamma_sat [kN/m3]": "gamma_sat",
    "c [kPa]": "c",
    "phi [°]": "phi",
    "E [kPa]": "E",
    "Cc": "Cc",
    "Cr": "Cr",
    "e0": "e0",
    "OCR": "ocr",
    "cv [m2/año]": "cv",
}
# valor que toma cada atributo cuando la celda está vacía (gamma es obligatoria)
VACIOS = {"nombre": "", "gamma_sat": None, "c": 0.0, "phi": 0.0, "E": None,
          "Cc": None, "Cr": None, "e0": None, "ocr": 1.0, "cv": None}
COLORES_ESTRATOS = ["#d9c9a3", "#c2b280", "#a3b18a", "#b5a28c", "#cdb4a0", "#9fa99a"]


def config_estratos(tabla: pd.DataFrame) -> dict:
    """column_config de st.data_editor para las columnas de estratos que tiene
    la tabla (límites y pasos de cada propiedad)."""
    columna = st.column_config.NumberColumn
    todas = {
        "Espesor [m]": columna(min_value=0.05, step=0.1, format="%.2f"),
        "gamma [kN/m3]": columna(min_value=5.0, max_value=30.0, step=0.5),
        "gamma_sat [kN/m3]": columna(min_value=5.0, max_value=30.0, step=0.5),
        "c [kPa]": columna(min_value=0.0, step=5.0, help="cu en arcillas con phi = 0; c' en suelos drenados"),
        "phi [°]": columna(min_value=0.0, max_value=45.0, step=1.0),
        "E [kPa]": columna(min_value=100.0, step=1000.0, format="%.0f"),
        "Cc": columna(min_value=0.0, max_value=3.0, step=0.01),
        "Cr": columna(min_value=0.0, max_value=1.0, step=0.01),
        "e0": columna(min_value=0.1, max_value=5.0, step=0.05),
        "OCR": columna(min_value=1.0, step=0.1),
        "cv [m2/año]": columna(min_value=0.01, step=0.1, help="Coeficiente de consolidación, para el asentamiento en el tiempo"),
    }
    return {c: v for c, v in todas.items() if c in tabla.columns}


def dibujar_estratos(ax, estratos, x0: float, x1: float, z_max: float, nf: float | None = None,
                     etiquetas: bool = True):
    """Bandas de los estratos entre x0 y x1 hasta la profundidad z_max, con el
    eje y hacia abajo (y = -z), su nombre a la derecha y el nivel freático."""
    from matplotlib.patches import Rectangle
    z = 0.0
    for i, e in enumerate(estratos):
        if z >= z_max:
            break
        alto = min(e.espesor, z_max - z)
        ax.add_patch(Rectangle((x0, -z - alto), x1 - x0, alto, color=COLORES_ESTRATOS[i % len(COLORES_ESTRATOS)],
                               ec="0.5", lw=0.5))
        if etiquetas:
            ax.text(x1 - 0.01 * (x1 - x0), -z - alto / 2, e.nombre or f"Estrato {i + 1}", ha="right",
                    va="center", fontsize=7)
        z += e.espesor
    if nf is not None and nf < z_max:
        ax.plot([x0, x1], [-nf, -nf], color="tab:blue", ls="--", lw=1)
        ax.plot(x0 + 0.9 * (x1 - x0), -nf, marker="v", color="tab:blue", ms=6, markeredgewidth=0,
                transform=ax.transData)


def mostrar_tabla(filas, decimales: dict[str, int] | None = None):
    """Muestra una tabla de resultados sin índice, con un guion en las celdas
    vacías (st.dataframe escribe None si no se le dice otra cosa) y cada
    columna numérica con sus decimales: los de `decimales` o 2.
    `filas` es una lista de diccionarios o un DataFrame."""
    df = filas if isinstance(filas, pd.DataFrame) else pd.DataFrame(filas)
    decimales = decimales or {}
    formato = {col: st.column_config.NumberColumn(format=f"%.{decimales.get(col, 2)}f")
               for col in df.columns if col in decimales or pd.api.types.is_float_dtype(df[col])}
    st.dataframe(df, hide_index=True, width="stretch", placeholder="—", column_config=formato)


def mostrar_perfil_interpretado(sondeo):
    """Cuadro "Perfil de diseño" de las páginas del SPT y del CPT: c, phi y E
    promediados del sondeo en cada estrato (ensayos.perfil_interpretado)."""
    _, tabla = perfil_interpretado(sondeo)
    mostrar_tabla([{
        "Estrato": t["estrato"], "Desde [m]": t["z1"], "Hasta [m]": t["z2"], "Lecturas": t["lecturas"],
        "Comportamiento": t["tipo"], "c [kPa]": t["c"], "phi [°]": t["phi"],
        "E [MPa]": None if t["E"] is None else t["E"] / 1000,
    } for t in tabla], {"Lecturas": 0, "c [kPa]": 1, "phi [°]": 1, "E [MPa]": 1})
    st.caption("Promedio de las lecturas de cada estrato: si la mayoría son granulares, phi (y E' si el ensayo "
               "lo da) con c = 0; si son finas, c = su con phi = 0 (análisis no drenado). Un estrato sin "
               "lecturas conserva los datos del perfil. Copie estos valores en la tabla de estratos de zapatas, "
               "pilotes o muros, o úselos con más criterio (por ejemplo, un valor inferior al promedio).")


def estratos_desde_tabla(tabla: pd.DataFrame) -> list[Estrato]:
    """Convierte las filas de la tabla en estratos. Ignora las filas sin espesor
    y las columnas que la tabla no tiene."""
    estratos = []
    for fila in tabla.to_dict("records"):
        if pd.isna(fila["Espesor [m]"]):
            continue
        datos = {}
        for columna, atributo in COLUMNAS.items():
            if columna not in fila:
                continue
            valor = fila[columna]
            if pd.isna(valor):
                if atributo == "gamma":
                    raise ValueError("Cada estrato necesita un peso unitario gamma.")
                valor = VACIOS[atributo]
            datos[atributo] = str(valor) if atributo == "nombre" else valor
        estratos.append(Estrato(**datos))
    return estratos


# ---------------------------------------------------------------------------
# Entradas de pilotes, comunes a las páginas de pilotes y de grupos de pilotes.
# Cada grupo de entradas tiene sus valores por defecto (para Flujo), la función
# que dibuja los widgets en su cuadro y la que arma las opciones del cálculo con
# los datos guardados (que se usa aunque el cuadro no esté abierto).
# ---------------------------------------------------------------------------

DEFECTOS_METODOS_PILOTE = {
    "metodo_punta": list(METODOS_PUNTA)[0], "metodo_arcilla": list(METODOS_ARCILLA)[0],
    "modo_K": "tipo", "K": 0.8, "modo_delta": "nsr", "r_delta": 0.67, "phi_R": 25.0,
    "usar_critica": True, "rel_critica": 15.0, "negativa": False, "z_neutro": 7.5,
}
DEFECTOS_ASENTAMIENTO_PILOTE = {"Es": None, "mu_s": 0.30, "xi": 0.60}
DEFECTOS_FS_PILOTE = {**{f"fsp_{c}": FS_PUNTA_NSR10[c] for c in CONDICIONES},
                      **{f"fss_{c}": FS_FUSTE_NSR10[c] for c in CONDICIONES}}


def entradas_metodos_pilote(f):
    """Widgets de los métodos de capacidad axial de un pilote (en el cuadro activo)."""
    c1, c2 = st.columns(2)
    f.widget(c1.selectbox, "metodo_punta", "Método de punta", list(METODOS_PUNTA), format_func=METODOS_PUNTA.get,
             help="Meyerhof: Nq* de la Tabla 11.5 de Das con el límite ql. Vesić: expansión de cavidades; en "
                  "suelos con fricción necesita el E del estrato de la punta.")
    metodo_arcilla = f.widget(c2.selectbox, "metodo_arcilla", "Fricción en arcillas (phi = 0)", list(METODOS_ARCILLA),
                              format_func=METODOS_ARCILLA.get,
                              help="alfa: f = alfa cu (NSR-10 Ec. H.4.7-3 o Tabla 11.10 de Das). beta: esfuerzos "
                                   "efectivos con phi_R y OCR. lambda: solo si todo el fuste está en arcilla.")
    modo_K = f.widget(c1.radio, "modo_K", "K en suelos con fricción", ["tipo", "propio"], horizontal=True,
                      format_func={"tipo": "Según el tipo de pilote", "propio": "Valor propio"}.get,
                      help="Coeficiente de presión lateral sobre el fuste. Das: K0 a 1.4 K0 en hincados de bajo "
                           "desplazamiento y K0 a 1.8 K0 en los de alto desplazamiento.")
    f.widget(c1.number_input, "K", "K", min_value=0.1, max_value=3.0, step=0.05, disabled=modo_K != "propio",
             help="Si se usa el valor por tipo, K = factor x (1 - sen phi') en cada estrato.")
    modo_delta = f.widget(c2.radio, "modo_delta", "Ángulo de fricción suelo-pilote", ["nsr", "das"], horizontal=True,
                          format_func={"nsr": "NSR-10: tan d = 2/3 tan phi", "das": "d = r phi (Das)"}.get,
                          help="La NSR-10 (Ec. H.4.7-2) toma la resistencia de la interfaz como 2/3 de la del "
                               "suelo. Das da delta' entre 0.5 y 0.8 phi'.")
    f.widget(c2.slider, "r_delta", "r = delta'/phi'", 0.5, 0.8, step=0.01, disabled=modo_delta != "das")
    f.widget(c2.number_input, "phi_R", "phi_R de la arcilla remoldeada [°]", min_value=10.0, max_value=40.0,
             step=1.0, disabled=metodo_arcilla != "beta",
             help="Ángulo de fricción drenado de la arcilla remoldeada, para el método beta.")
    usar_critica = f.widget(c1.checkbox, "usar_critica", "Limitar la fricción bajo la profundidad crítica",
                            help="Das: en arenas la fricción deja de crecer por debajo de unos 15 D.")
    f.widget(c1.number_input, "rel_critica", "Profundidad crítica / D", min_value=10.0, max_value=30.0, step=1.0,
             disabled=not usar_critica)
    negativa = f.widget(c1.checkbox, "negativa", "Hay fricción negativa",
                        help="El suelo de arriba se asienta más que el pilote (relleno reciente, arcilla que se "
                             "consolida, descenso del nivel freático) y lo carga hacia abajo.")
    f.widget(c1.number_input, "z_neutro", "Profundidad del plano neutro [m]", min_value=0.0, max_value=80.0,
             step=0.5, disabled=not negativa,
             help="Por encima, la fricción es negativa. En pilotes de punta se puede suponer en la punta; si no, "
                  "cerca del fondo del estrato que se asienta.")


def opciones_metodos_pilote(d) -> dict:
    """Opciones de capacidad_pilote (sin la condición ni los factores de
    seguridad) a partir de los datos guardados."""
    return dict(metodo_arcilla=d.metodo_arcilla, K=d.K if d.modo_K == "propio" else None,
                relacion_delta=d.r_delta if d.modo_delta == "das" else None,
                phi_R=d.phi_R if d.metodo_arcilla == "beta" else None,
                relacion_critica=d.rel_critica if d.usar_critica else None,
                z_neutro=d.z_neutro if d.negativa else None)


def es_punta(perfil: PerfilSuelo, pilote: Pilote) -> float:
    """E del estrato de la punta (30 000 kPa si no lo tiene)."""
    return perfil.estrato_en(min(pilote.z_punta, perfil.profundidad_total)).E or 30000.0


def entradas_asentamiento_pilote(f, E_punta: float):
    """Widgets de los parámetros del asentamiento elástico de un pilote."""
    c1, c2, c3 = st.columns(3)
    f.widget(c1.number_input, "Es", "Es del suelo en la punta [kPa]", min_value=100.0, max_value=2e6, step=1000.0,
             format="%.0f", placeholder=f"{E_punta:.0f} (del perfil)",
             help="Vacío: el E del estrato de la punta (30 000 kPa si no lo tiene).")
    f.widget(c2.number_input, "mu_s", "Relación de Poisson del suelo", min_value=0.1, max_value=0.49, step=0.01)
    f.widget(c3.number_input, "xi", "xi (reparto de la fricción)", min_value=0.50, max_value=0.67, step=0.01,
             help="0.5 si la fricción es uniforme o parabólica a lo largo del fuste; 0.67 si es triangular (crece "
                  "con la profundidad).")


def entradas_factores_seguridad(f, condicion: str):
    """Widgets de los factores de seguridad de la punta y del fuste, con los
    mínimos de la NSR-10 para la condición de carga como valores por defecto."""
    st.caption(f"Condición: {CONDICIONES[condicion]} (se cambia en Configuración). Mínimos de la NSR-10: punta "
               f"{FS_PUNTA_NSR10[condicion]:g} (Tabla H.4.7-1) y fricción {FS_FUSTE_NSR10[condicion]:g} "
               "(H.4.7.2 con la Tabla H.2.4-1).")
    c1, c2 = st.columns(2)
    FS_p = f.widget(c1.number_input, f"fsp_{condicion}", "FS de la punta", min_value=1.0, max_value=5.0, step=0.1,
                    help="Factor de seguridad indirecto de la punta.")
    FS_s = f.widget(c2.number_input, f"fss_{condicion}", "FS del fuste", min_value=1.0, max_value=5.0, step=0.05,
                    help="Factor de seguridad de la fricción, FS_L = tau_L / tau_A.")
    if FS_p < FS_PUNTA_NSR10[condicion] or FS_s < FS_FUSTE_NSR10[condicion]:
        st.warning("Hay un factor menor que el mínimo de la NSR-10. Solo con pruebas de carga se pueden reducir, "
                   "y no por debajo del 80 % (H.4.7.3).")


def opcion_condicion_pilote():
    """Opción de configuración de la condición de carga de los pilotes."""
    from flujo_app import Opcion
    return Opcion("condicion", "Condición de carga", st.selectbox, {
        "format_func": CONDICIONES.get,
        "help": "Fija los factores de seguridad mínimos de la NSR-10: Tabla H.4.7-1 para la punta y Tabla "
                "H.2.4-1 para la fricción (H.4.7.2)."}, (list(CONDICIONES),))


