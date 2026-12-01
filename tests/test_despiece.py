import math

import pytest

from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata
from geotecnia_nsr10.estructural import despiece


def test_longitud_desarrollo_recta_barra_4():
    # ld = fy / (2.1 * sqrt(f'c)) * db = 420 / (2.1 * 4.583) * 12.7 mm = 554 mm
    assert despiece.longitud_desarrollo_recta(0.0127, 21, 420) == pytest.approx(0.554, abs=0.002)


def test_longitud_desarrollo_barra_7_usa_coeficiente_1_7():
    ld = despiece.longitud_desarrollo_recta(0.0222, 21, 420)
    assert ld == pytest.approx(420 / (1.7 * math.sqrt(21)) * 0.0222)


def test_longitud_gancho_y_minimos():
    # ldh = 0.24 * 420 / 4.583 * 12.7 mm = 279 mm
    assert despiece.longitud_desarrollo_gancho(0.0127, 21, 420) == pytest.approx(0.279, abs=0.002)
    # Con f'c alto gobierna el mínimo de 150 mm
    assert despiece.longitud_desarrollo_gancho(0.0127, 80, 280) == pytest.approx(0.15)


@pytest.mark.parametrize("disponible, tipo", [(0.60, "recta"), (0.40, "gancho 90°"), (0.20, "insuficiente")])
def test_tipo_de_anclaje(disponible, tipo):
    assert despiece.anclaje("#4", disponible, 21, 420)["tipo"] == tipo


def test_fila_con_gancho_agrega_12db_por_extremo():
    # lado 1.4 m, columna 0.4 -> disponible = 0.5 - 0.075 = 0.425 m < ld = 0.554 -> gancho
    f = despiece.fila_despiece("X", 10, "#4", 1.4, 0.4, 0.075, 21, 420)
    assert f["forma"] == "gancho 90°"
    assert f["longitud"] == pytest.approx(1.4 - 0.15 + 2 * 12 * 0.0127)
    assert f["peso"] == pytest.approx(10 * f["longitud"] * 0.994)


def test_despiece_en_diseno_completo():
    r = disenar_zapata(Cargas(PD=600, PL=300), Columna(0.4, 0.4), q_adm=250)
    assert [f["marca"] for f in r.despiece] == ["X", "Y"]
    total = sum(f["peso"] for f in r.despiece)
    assert r.cantidades["acero_kg"] == pytest.approx(total)
    assert r.cantidades["concreto_m3"] == pytest.approx(r.B * r.L * r.h)
    assert "DESPIECE" in r.resumen()


def test_despiece_rectangular_separa_banda():
    r = disenar_zapata(Cargas(PD=500, PL=250), Columna(0.5, 0.3), q_adm=300,
                       opciones=Opciones(relacion_LB=1.5))
    marcas = [f["marca"] for f in r.despiece]
    assert marcas == ["X1", "X2", "Y"]
