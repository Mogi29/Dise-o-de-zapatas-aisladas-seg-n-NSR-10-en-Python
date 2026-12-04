"""Marco de trabajo por cuadros y etapas para las páginas de la app (idea
tomada de GEO5; diseño y textos propios):

- a la derecha, el panel de cuadros en el orden del flujo de trabajo
  (proyecto, configuración, geometría, suelos, agua, ..., análisis);
- arriba, la barra de etapas de construcción (1, 2, ...; + y -);
- en el centro, el dibujo del modelo, siempre visible;
- debajo, solo el cuadro activo.

Los datos se guardan en st.session_state, así que no se pierden al cambiar
de cuadro o de etapa. Cada dato vive en uno de dos lugares, según dónde esté
su valor por defecto: `comun` (igual en todas las etapas: geometría, suelos,
configuración) o `etapa` (cada etapa tiene el suyo: agua, sobrecarga...).
Una etapa nueva copia los datos de la etapa activa.

Uso en una página:

    f = Flujo("empujes", CUADROS, comun={"H": 6.0, ...}, etapa={"q": 10.0, ...})
    with f.cuadro:
        if f.activo == "geometria":
            f.widget(st.number_input, "H", "Altura H [m]", min_value=0.5)
    with f.dibujo:
        ...  # dibujo con f.valor("H"), f.valor("q")
"""

from __future__ import annotations

import copy
import io
from dataclasses import dataclass, field
from datetime import date
from types import SimpleNamespace
from typing import Callable

import streamlit as st


@dataclass(frozen=True)
class Cuadro:
    clave: str
    titulo: str
    icono: str          # ícono de Material, p. ej. ":material/layers:"
    grupo: int = 0      # el panel pone una raya entre grupos distintos


class Flujo:
    def __init__(self, pagina: str, cuadros: list[Cuadro], comun: dict, etapa: dict | None = None):
        """`etapa` vacío o None: la página no tiene etapas y no se muestra la barra."""
        self.pagina = pagina
        self.cuadros = cuadros
        self.con_etapas = bool(etapa)
        etapa = etapa or {}
        clave = f"_flujo_{pagina}"
        if clave not in st.session_state:
            st.session_state[clave] = {"comun": {}, "etapas": [{}], "etapa": 0, "activo": cuadros[0].clave}
        self._estado = st.session_state[clave]
        # datos que falten (la primera vez, o si la página agregó datos nuevos)
        comun = {"proyecto_nombre": "", "proyecto_autor": "", "proyecto_descripcion": "", **comun}
        for nombre, valor in comun.items():
            self._estado["comun"].setdefault(nombre, copy.deepcopy(valor))
        for datos in self._estado["etapas"]:
            for nombre, valor in etapa.items():
                datos.setdefault(nombre, copy.deepcopy(valor))
        if self.activo not in {c.clave for c in cuadros}:
            self._estado["activo"] = cuadros[0].clave

        st.html(f"""<style>
            .st-key-{pagina}_panel button {{justify-content: flex-start; padding: 0.15rem 0.6rem;
                                             min-height: 2rem;}}
            .st-key-{pagina}_panel button > div {{justify-content: flex-start; width: 100%;}}
            .st-key-{pagina}_panel button p {{text-align: left;}}
            .st-key-{pagina}_panel hr {{margin: 0.25rem 0;}}
        </style>""")
        principal, panel = st.columns([4, 1], gap="medium")
        with principal:
            if self.con_etapas:
                self._barra_etapas()
            self.dibujo = st.container(border=True)
            self.cuadro = st.container()
        with panel:
            self._panel()

    # --- estado ------------------------------------------------------------
    @property
    def etapa(self) -> int:
        return self._estado["etapa"]

    @property
    def n_etapas(self) -> int:
        return len(self._estado["etapas"])

    @property
    def activo(self) -> str:
        return self._estado["activo"]

    @property
    def comun(self) -> dict:
        return self._estado["comun"]

    def datos_etapa(self, i: int | None = None) -> dict:
        return self._estado["etapas"][self.etapa if i is None else i]

    def valor(self, nombre: str, etapa: int | None = None):
        """Valor actual de un dato (de la etapa indicada o de la activa)."""
        datos = self.datos_etapa(etapa)
        return datos[nombre] if nombre in datos else self.comun[nombre]

    def datos(self, etapa: int | None = None) -> SimpleNamespace:
        """Todos los datos (comunes y de la etapa) como atributos: d.H, d.q, ..."""
        return SimpleNamespace(**self.comun, **self.datos_etapa(etapa))

    def es_de_etapa(self, nombre: str) -> bool:
        return nombre in self.datos_etapa()

    # --- widgets ligados a los datos ----------------------------------------
    def _destino(self, nombre: str) -> tuple[dict, str]:
        if self.es_de_etapa(nombre):
            return self.datos_etapa(), f"{self.pagina}_e{self.etapa}_{nombre}"
        return self.comun, f"{self.pagina}_{nombre}"

    def widget(self, funcion, nombre: str, etiqueta: str, *args, **kwargs):
        """Crea el widget `funcion` (st.number_input, st.selectbox, ...) ligado
        al dato `nombre`: toma su valor guardado y guarda el nuevo. No se le
        pasa value ni index: el valor sale de los datos."""
        datos, clave = self._destino(nombre)
        if clave not in st.session_state:  # el widget no estaba en pantalla: se siembra
            st.session_state[clave] = datos[nombre]
        valor = funcion(etiqueta, *args, key=clave, **kwargs)
        datos[nombre] = valor
        return valor

    def tabla(self, nombre: str, **kwargs):
        """st.data_editor ligado al dato `nombre` (un DataFrame). Mientras el
        cuadro está en pantalla el editor trabaja sobre una copia fija (la
        base) y guarda sus cambios; al volver al cuadro, la base es el último
        DataFrame guardado."""
        datos, clave = self._destino(nombre)
        base = f"{clave}__base"
        if clave not in st.session_state:
            st.session_state[base] = datos[nombre]
        df = st.data_editor(st.session_state[base], key=clave, **kwargs)
        datos[nombre] = df
        return df

    # --- panel de cuadros -------------------------------------------------------
    def _abrir(self, clave: str):
        self._estado["activo"] = clave

    def _panel(self):
        with st.container(key=f"{self.pagina}_panel", border=True, gap="small"):
            st.markdown("**Cuadros**")
            grupo = self.cuadros[0].grupo
            for c in self.cuadros:
                if c.grupo != grupo:
                    st.markdown("<hr>", unsafe_allow_html=True)
                    grupo = c.grupo
                st.button(c.titulo, icon=c.icono, key=f"{self.pagina}_cuadro_{c.clave}", width="stretch",
                          type="primary" if c.clave == self.activo else "tertiary",
                          on_click=self._abrir, args=(c.clave,))

    # --- etapas -----------------------------------------------------------------
    def _elegir_etapa(self):
        valor = st.session_state[f"{self.pagina}_etapa"]
        if valor is not None:  # volver a hacer clic en la etapa activa no la quita
            self._estado["etapa"] = valor

    def _agregar_etapa(self):
        self._estado["etapas"].append(copy.deepcopy(self.datos_etapa()))
        self._estado["etapa"] = self.n_etapas - 1

    def _quitar_etapa(self):
        if self.n_etapas > 1:
            self._estado["etapas"].pop()
            self._estado["etapa"] = min(self.etapa, self.n_etapas - 1)

    def _barra_etapas(self):
        clave = f"{self.pagina}_etapa"
        st.session_state[clave] = self.etapa
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown("**Etapa**", width="content")
            st.segmented_control("Etapa", list(range(self.n_etapas)), format_func=lambda i: str(i + 1),
                                 key=clave, on_change=self._elegir_etapa, label_visibility="collapsed")
            st.button("", icon=":material/add:", key=f"{self.pagina}_etapa_mas", on_click=self._agregar_etapa,
                      help="Agregar una etapa: copia el agua, la sobrecarga y los demás datos propios de la "
                           "etapa activa. La geometría y los suelos son comunes a todas las etapas.")
            st.button("", icon=":material/remove:", key=f"{self.pagina}_etapa_menos",
                      on_click=self._quitar_etapa, disabled=self.n_etapas == 1, help="Quitar la última etapa.")

    def nota_etapa(self, nombre: str):
        """Leyenda que dice si el dato `nombre` es de la etapa o común (solo
        en las páginas con etapas)."""
        if not self.con_etapas:
            return
        if self.es_de_etapa(nombre):
            st.caption(f"Dato propio de la etapa {self.etapa + 1}: cada etapa puede tener uno distinto.")
        else:
            st.caption("Dato común a todas las etapas.")

    def cuadro_proyecto(self):
        """Cuadro Proyecto: datos de identificación (no entran en el cálculo)."""
        self.widget(st.text_input, "proyecto_nombre", "Nombre del proyecto")
        self.widget(st.text_input, "proyecto_autor", "Autor")
        self.widget(st.text_area, "proyecto_descripcion", "Descripción", height=100)

    def memoria(self, texto: str, titulo: str):
        """Cuadro Memoria de cálculo: el texto en pantalla y los botones para
        descargarlo en texto plano y en Word, con los datos del cuadro Proyecto."""
        st.code(texto, language=None)
        c = self.comun
        nombre = f"memoria_{self.pagina}"
        with st.container(horizontal=True):
            st.download_button("Descargar .txt", "\n".join(_cabecera(titulo, c) + ["", texto]), f"{nombre}.txt",
                               "text/plain", icon=":material/download:", key=f"{self.pagina}_memoria_txt")
            try:
                datos = memoria_docx(titulo, c, texto)
            except ImportError:
                st.caption("Para descargar en Word instale python-docx (pip install python-docx).")
            else:
                st.download_button("Descargar Word", datos, f"{nombre}.docx",
                                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                   icon=":material/description:", key=f"{self.pagina}_memoria_docx")

    def cuadro_configuracion(self, opciones: list[Opcion], texto: str = ""):
        """Cuadro Configuración: la lista de opciones con su valor actual y el
        botón Editar, que abre la ventana de configuración."""
        if texto:
            st.markdown(texto)
        filas = "\n".join(f"| {o.etiqueta} | {o.texto(self.comun[o.nombre])} |" for o in opciones)
        st.markdown("| Opción | Valor |\n|---|---|\n" + filas)
        if st.button("Editar", icon=":material/edit:", key=f"{self.pagina}_editar_configuracion"):
            dialogo_configuracion(self, opciones)


@dataclass(frozen=True)
class Opcion:
    """Una opción de la ventana de configuración: un dato común editado con
    `funcion` (st.selectbox, st.number_input, st.checkbox, ...) y sus kwargs."""
    nombre: str
    etiqueta: str
    funcion: Callable
    kwargs: dict = field(default_factory=dict)
    args: tuple = ()

    def texto(self, valor) -> str:
        if "format_func" in self.kwargs:
            return str(self.kwargs["format_func"](valor))
        if isinstance(valor, bool):
            return "Sí" if valor else "No"
        if isinstance(valor, float):
            return f"{valor:g}"
        return str(valor)


@st.dialog("Editar la configuración actual", width="large")
def dialogo_configuracion(flujo: Flujo, opciones: list[Opcion]):
    """Ventana de configuración. Los widgets trabajan sobre copias de los datos
    y los cambios se guardan solo con Aceptar."""
    claves = {o.nombre: f"{flujo.pagina}_dialogo_{o.nombre}" for o in opciones}

    def cerrar(guardar: bool):
        for o in opciones:
            if guardar:
                flujo.comun[o.nombre] = st.session_state[claves[o.nombre]]
            st.session_state.pop(claves[o.nombre], None)
        st.rerun()

    for o in opciones:
        if claves[o.nombre] not in st.session_state:
            st.session_state[claves[o.nombre]] = flujo.comun[o.nombre]
        o.funcion(o.etiqueta, *o.args, key=claves[o.nombre], **o.kwargs)
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("Aceptar", icon=":material/check:", type="primary"):
            cerrar(True)
        if st.button("Cancelar", icon=":material/close:"):
            cerrar(False)


def _cabecera(titulo: str, proyecto: dict) -> list[str]:
    """Líneas de encabezado de la memoria: título, datos del proyecto y fecha."""
    lineas = [titulo.upper()]
    for etiqueta, clave in (("Proyecto", "proyecto_nombre"), ("Autor", "proyecto_autor"),
                            ("Descripción", "proyecto_descripcion")):
        if proyecto.get(clave):
            lineas.append(f"{etiqueta}: {proyecto[clave]}")
    lineas.append(f"Fecha: {date.today():%Y-%m-%d}. Calculado con geotecnia-nsr10.")
    return lineas


def memoria_docx(titulo: str, proyecto: dict, texto: str) -> bytes:
    """Memoria de cálculo en Word (.docx): hoja horizontal, encabezado con los
    datos del proyecto y el texto de la memoria en letra de ancho fijo, para
    que las tablas queden alineadas. El autor del archivo es el del proyecto."""
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Inches, Pt

    doc = Document()
    seccion = doc.sections[0]
    seccion.orientation = WD_ORIENT.LANDSCAPE
    seccion.page_width, seccion.page_height = Inches(11), Inches(8.5)
    for lado in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(seccion, lado, Inches(0.6))
    cabecera = _cabecera(titulo, proyecto)
    doc.add_heading(cabecera[0].capitalize(), level=1)
    for linea in cabecera[1:]:
        doc.add_paragraph(linea)
    parrafo = doc.add_paragraph()
    lineas = texto.splitlines()
    for i, linea in enumerate(lineas):
        run = parrafo.add_run(linea)
        run.font.name = "Consolas"
        run.font.size = Pt(8)
        if i < len(lineas) - 1:
            run.add_break()
    props = doc.core_properties
    props.title = titulo
    props.author = props.last_modified_by = proyecto.get("proyecto_autor", "")
    props.comments = ""
    salida = io.BytesIO()
    doc.save(salida)
    return salida.getvalue()
