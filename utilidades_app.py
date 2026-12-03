"""Utilidades comunes a las páginas de la app de Streamlit."""

import pandas as pd
import streamlit as st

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
}
# valor que toma cada atributo cuando la celda está vacía (gamma es obligatoria)
VACIOS = {"nombre": "", "gamma_sat": None, "c": 0.0, "phi": 0.0, "E": None,
          "Cc": None, "Cr": None, "e0": None, "ocr": 1.0}
COLORES_ESTRATOS = ["#d9c9a3", "#c2b280", "#a3b18a", "#b5a28c", "#cdb4a0", "#9fa99a"]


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
# Entradas de pilotes, comunes a las páginas de pilotes y de grupos de pilotes
# ---------------------------------------------------------------------------

def entradas_metodos_pilote() -> dict:
    """Cuadro de los métodos de capacidad axial de un pilote. Devuelve
    metodo_punta, "opciones" (las de capacidad_pilote, sin la condición ni
    los factores de seguridad) y modo_K y phi_R para las notas de la página."""
    c1, c2 = st.columns(2)
    metodo_punta = c1.selectbox("Método de punta", list(METODOS_PUNTA), format_func=METODOS_PUNTA.get,
                                help="Meyerhof: Nq* de la Tabla 11.5 de Das con el límite ql. Vesić: "
                                     "expansión de cavidades; en suelos con fricción necesita el E del "
                                     "estrato de la punta.")
    metodo_arcilla = c2.selectbox("Fricción en arcillas (phi = 0)", list(METODOS_ARCILLA),
                                  format_func=METODOS_ARCILLA.get,
                                  help="alfa: f = alfa cu (NSR-10 Ec. H.4.7-3 o Tabla 11.10 de Das). beta: "
                                       "esfuerzos efectivos con phi_R y OCR. lambda: solo si todo el fuste "
                                       "está en arcilla.")
    modo_K = c1.radio("K en suelos con fricción", ["tipo", "propio"], horizontal=True,
                      format_func={"tipo": "Según el tipo de pilote", "propio": "Valor propio"}.get,
                      help="Coeficiente de presión lateral sobre el fuste. Das: K0 a 1.4 K0 en hincados de "
                           "bajo desplazamiento y K0 a 1.8 K0 en los de alto desplazamiento.")
    K = c1.number_input("K", 0.1, 3.0, 0.8, 0.05, disabled=modo_K != "propio",
                        help="Si se usa el valor por tipo, K = factor x (1 - sen phi') en cada estrato.")
    modo_delta = c2.radio("Ángulo de fricción suelo-pilote", ["nsr", "das"], horizontal=True,
                          format_func={"nsr": "NSR-10: tan d = 2/3 tan phi", "das": "d = r phi (Das)"}.get,
                          help="La NSR-10 (Ec. H.4.7-2) toma la resistencia de la interfaz como 2/3 de la "
                               "del suelo. Das da delta' entre 0.5 y 0.8 phi'.")
    r_delta = c2.slider("r = delta'/phi'", 0.5, 0.8, 0.67, 0.01, disabled=modo_delta != "das")
    phi_R = c2.number_input("phi_R de la arcilla remoldeada [°]", 10.0, 40.0, 25.0, 1.0,
                            disabled=metodo_arcilla != "beta",
                            help="Ángulo de fricción drenado de la arcilla remoldeada, para el método beta.")
    usar_critica = c1.checkbox("Limitar la fricción bajo la profundidad crítica", value=True,
                               help="Das: en arenas la fricción deja de crecer por debajo de unos 15 D.")
    rel_critica = c1.number_input("Profundidad crítica / D", 10.0, 30.0, 15.0, 1.0, disabled=not usar_critica)
    negativa = c1.checkbox("Hay fricción negativa", value=False,
                           help="El suelo de arriba se asienta más que el pilote (relleno reciente, arcilla "
                                "que se consolida, descenso del nivel freático) y lo carga hacia abajo.")
    z_neutro = c1.number_input("Profundidad del plano neutro [m]", 0.0, 80.0, 7.5, 0.5, disabled=not negativa,
                               help="Por encima, la fricción es negativa. En pilotes de punta se puede "
                                    "suponer en la punta; si no, cerca del fondo del estrato que se asienta.")
    opciones = dict(metodo_arcilla=metodo_arcilla, K=K if modo_K == "propio" else None,
                    relacion_delta=r_delta if modo_delta == "das" else None,
                    phi_R=phi_R if metodo_arcilla == "beta" else None,
                    relacion_critica=rel_critica if usar_critica else None,
                    z_neutro=z_neutro if negativa else None)
    return {"metodo_punta": metodo_punta, "opciones": opciones, "modo_K": modo_K, "phi_R": phi_R}


def entradas_asentamiento_pilote(perfil: PerfilSuelo, pilote: Pilote) -> tuple[float, float, float]:
    """Parámetros del asentamiento elástico de un pilote: Es, mu_s y xi."""
    c1, c2, c3 = st.columns(3)
    E_punta = perfil.estrato_en(min(pilote.z_punta, perfil.profundidad_total)).E
    Es = c1.number_input("Es del suelo en la punta [kPa]", 100.0, 2e6, float(E_punta or 30000.0), 1000.0,
                         format="%.0f", help="Por defecto, el E del estrato de la punta (30 000 kPa si no "
                                             "lo tiene).")
    mu_s = c2.number_input("Relación de Poisson del suelo", 0.1, 0.49, 0.30, 0.01)
    xi = c3.number_input("xi (reparto de la fricción)", 0.50, 0.67, 0.60, 0.01,
                         help="0.5 si la fricción es uniforme o parabólica a lo largo del fuste; 0.67 si es "
                              "triangular (crece con la profundidad).")
    return Es, mu_s, xi


def entradas_factores_seguridad(condicion: str) -> tuple[float, float]:
    """Factores de seguridad de la punta y del fuste, con los mínimos de la
    NSR-10 para la condición de carga como valores por defecto."""
    st.caption(f"Condición: {CONDICIONES[condicion]}. Mínimos de la NSR-10: punta "
               f"{FS_PUNTA_NSR10[condicion]:g} (Tabla H.4.7-1) y fricción {FS_FUSTE_NSR10[condicion]:g} "
               "(H.4.7.2 con la Tabla H.2.4-1).")
    c1, c2 = st.columns(2)
    FS_p = c1.number_input("FS de la punta", 1.0, 5.0, FS_PUNTA_NSR10[condicion], 0.1, key=f"fsp_{condicion}",
                           help="Factor de seguridad indirecto de la punta.")
    FS_s = c2.number_input("FS del fuste", 1.0, 5.0, FS_FUSTE_NSR10[condicion], 0.05, key=f"fss_{condicion}",
                           help="Factor de seguridad de la fricción, FS_L = tau_L / tau_A.")
    if FS_p < FS_PUNTA_NSR10[condicion] or FS_s < FS_FUSTE_NSR10[condicion]:
        st.warning("Hay un factor menor que el mínimo de la NSR-10. Solo con pruebas de carga se pueden "
                   "reducir, y no por debajo del 80 % (H.4.7.3).")
    return FS_p, FS_s
