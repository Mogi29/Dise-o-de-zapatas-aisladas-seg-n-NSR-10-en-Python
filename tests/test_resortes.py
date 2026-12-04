"""Pruebas del grupo de pilotes por el método de resortes (dado rígido).

Comprobaciones con soluciones cerradas:
- sin carga horizontal, con kv iguales y cabezas articuladas, el reparto axial es el del dado rígido
  N_i = V/n + M x_i / suma x² (cargas_en_pilotes); con cabezas empotradas los momentos en las cabezas
  toman parte de M (suma N_i x_i + suma M_i = M);
- con kv muy grande el dado no gira y cada pilote es un pilote de cabeza empotrada con H/n;
- la rigidez de la cabeza es simétrica (reciprocidad de Maxwell-Betti) y reproduce los desplazamientos
  de la viga sobre resortes.
"""

import pytest

from geotecnia_nsr10.pilotes import Pilote
from geotecnia_nsr10.pilotes.lateral import analisis_lateral
from geotecnia_nsr10.pilotes.resortes import grupo_resortes, rigidez_cabeza

PILOTE = Pilote(0.6, 15)
NH = 8000.0


def test_rigidez_cabeza_simetrica_y_consistente():
    K = rigidez_cabeza(PILOTE, nh=NH)
    assert K[0][1] == pytest.approx(K[1][0], rel=1e-6)
    # con la rigidez se recupera el desplazamiento que da la viga con H = 100, M = 50
    r = analisis_lateral(PILOTE, 100, 50, nh=NH)
    y, phi = r.y_cabeza, -r.theta_cabeza
    assert K[0][0] * y + K[0][1] * phi == pytest.approx(100, rel=1e-6)
    assert K[1][0] * y + K[1][1] * phi == pytest.approx(50, rel=1e-6)
    # articulada: solo la rigidez lateral de la cabeza libre
    Ka = rigidez_cabeza(PILOTE, nh=NH, union="articulada")
    assert Ka[0][0] == pytest.approx(1 / analisis_lateral(PILOTE, 1, 0, nh=NH).y_cabeza)


def test_sin_carga_horizontal_reparto_del_dado_rigido():
    xs = [-1.8, 0.0, 1.8]
    r = grupo_resortes(PILOTE, xs, kv=150e3, V=2400, M=360, nh=NH, union="articulada")
    sx2 = sum(x * x for x in xs)
    for p in r.pilotes:
        assert p["N"] == pytest.approx(2400 / 3 + 360 * p["x"] / sx2, rel=1e-6)
        assert p["H"] == pytest.approx(0, abs=1e-9) and p["M"] == 0
    assert r.w == pytest.approx(2400 / 3 / 150e3, rel=1e-6)
    # empotradas: el giro del dado induce momentos en las cabezas, que toman parte de M
    r = grupo_resortes(PILOTE, xs, kv=150e3, V=2400, M=360, nh=NH)
    assert sum(p["N"] * p["x"] + p["M"] for p in r.pilotes) == pytest.approx(360, rel=1e-6)
    assert sum(p["N"] for p in r.pilotes) == pytest.approx(2400, rel=1e-9)
    assert sum(p["H"] for p in r.pilotes) == pytest.approx(0, abs=1e-6)
    assert max(p["N"] for p in r.pilotes) < 2400 / 3 + 360 * 1.8 / sx2


def test_kv_muy_grande_cada_pilote_empotrado_con_h_sobre_n():
    r = grupo_resortes(PILOTE, [-1.5, 1.5], kv=1e12, V=1000, H=120, nh=NH)
    emp = analisis_lateral(PILOTE, 60, nh=NH, cabeza="empotrada")
    assert r.omega == pytest.approx(0, abs=1e-9)
    assert r.u == pytest.approx(emp.y_cabeza, rel=1e-4)
    for p in r.pilotes:
        assert p["H"] == pytest.approx(60, rel=1e-4)
        # momento de empotramiento en la cabeza, con el signo de Das (negativo con H positiva)
        assert p["M"] == pytest.approx(emp.M_cabeza, rel=1e-3) and p["M"] < 0
    # equilibrio global
    assert sum(p["N"] for p in r.pilotes) == pytest.approx(1000)
    assert sum(p["H"] for p in r.pilotes) == pytest.approx(120)


def test_errores():
    with pytest.raises(ValueError):
        grupo_resortes(PILOTE, [0.0], kv=1e5, V=100, nh=NH)
    with pytest.raises(ValueError):
        grupo_resortes(PILOTE, [-1, 1], kv=0, V=100, nh=NH)
    with pytest.raises(ValueError):
        rigidez_cabeza(PILOTE, nh=NH, union="soldada")
