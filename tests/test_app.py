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
