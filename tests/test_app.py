"""Prueba de humo de la app: cada página abre todos sus cuadros con los
valores por defecto sin excepciones ni mensajes de error.

Se salta si Streamlit no está instalado (pip install -e ".[app,dev]")."""

import re
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

PAGINAS = Path(__file__).resolve().parent.parent / "paginas"


@pytest.mark.parametrize("pagina", sorted(p.stem for p in PAGINAS.glob("*.py")))
def test_pagina_abre_todos_los_cuadros(pagina):
    archivo = PAGINAS / f"{pagina}.py"
    claves = re.findall(r'Cuadro\("(\w+)"', archivo.read_text(encoding="utf-8"))
    at = AppTest.from_file(str(archivo), default_timeout=120).run()
    problemas = [f"al abrir: {e.value}" for e in list(at.exception) + list(at.error)]
    for clave in claves:
        botones = [b for b in at.button if b.key == f"{pagina}_cuadro_{clave}"]
        if not botones:
            continue
        at = botones[0].click().run()
        problemas += [f"{clave}: {e.value}" for e in list(at.exception) + list(at.error)]
    assert not problemas, problemas


def test_memoria_en_word():
    docx = pytest.importorskip("docx")
    import io

    from flujo_app import memoria_docx
    proyecto = {"proyecto_nombre": "Bodega", "proyecto_autor": "Ing. Pérez", "proyecto_descripcion": ""}
    datos = memoria_docx("Memoria de prueba", proyecto, "linea 1\n  z =  1.00  S = 2.0 mm")
    doc = docx.Document(io.BytesIO(datos))
    assert doc.core_properties.author == "Ing. Pérez"
    assert doc.core_properties.comments == ""
    texto = "\n".join(p.text for p in doc.paragraphs)
    assert "Proyecto: Bodega" in texto and "z =  1.00  S = 2.0 mm" in texto
    assert doc.sections[0].page_width > doc.sections[0].page_height  # hoja horizontal
