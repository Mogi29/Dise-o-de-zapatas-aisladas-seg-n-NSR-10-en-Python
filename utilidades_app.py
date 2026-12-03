"""Utilidades comunes a las páginas de la app de Streamlit."""

import pandas as pd
import streamlit as st

from geotecnia_nsr10.suelo import Estrato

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
