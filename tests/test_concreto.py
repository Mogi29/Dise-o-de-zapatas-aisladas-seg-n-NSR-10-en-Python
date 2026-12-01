import math

import pytest

from geotecnia_nsr10.estructural import concreto
from geotecnia_nsr10.estructural.barras import seleccionar_barras


def test_punzonamiento_calculo_manual():
    # qu = 300 kPa, zapata 2x2 m, columna 0.4x0.4, d = 0.40 m, f'c = 21 MPa
    # b0 = 4*(0.8) = 3.2 m ; Vu = 300*(4 - 0.64) = 1008 kN
    # Gobierna 0.33*sqrt(21)*1000*3.2*0.4 = 1935.7 kN ; phiVc = 1451.8 kN
    r = concreto.punzonamiento(300, 2, 2, 0.4, 0.4, 0.40, 21)
    assert r["b0"] == pytest.approx(3.2)
    assert r["Vu"] == pytest.approx(1008)
    assert r["Vc"] == pytest.approx(1935.7, abs=0.1)
    assert r["phiVc"] == pytest.approx(1451.8, abs=0.1)
    assert r["cumple"]


def test_punzonamiento_columna_alargada_gobierna_beta():
    # beta = 3 -> 0.17*(1 + 2/3) = 0.283 < 0.33, gobierna la primera ecuación
    r = concreto.punzonamiento(300, 3, 3, 0.9, 0.3, 0.5, 21)
    k = math.sqrt(21) * 1000 * r["b0"] * 0.5
    assert r["Vc"] == pytest.approx(0.17 * (1 + 2 / 3) * k)


def test_cortante_una_direccion():
    # zapata 2.4 m, columna 0.4, d = 0.4 -> x = 1.0 - 0.4 = 0.6 m
    r = concreto.cortante_una_direccion(250, 2.4, 2.4, 0.4, 0.4, 21)
    assert r["Vu"] == pytest.approx(250 * 2.4 * 0.6)
    assert r["Vc"] == pytest.approx(0.17 * math.sqrt(21) * 1000 * 2.4 * 0.4)


def test_flexion_equilibrio_interno():
    # El acero calculado debe dar phi*Mn = Mu (bloque de Whitney)
    Mu, b, d, h, fc, fy = 200, 1.0, 0.50, 0.60, 21, 420
    r = concreto.acero_flexion(Mu, b, d, h, fc, fy)
    As = r["As_req"]  # mm2
    a = As * fy / (0.85 * fc * b * 1000)  # mm
    phiMn = 0.9 * As * fy * (d * 1000 - a / 2) / 1e6  # kN·m
    assert phiMn == pytest.approx(Mu, rel=1e-6)
    assert As == pytest.approx(1086, abs=2)
    assert r["cumple"]


def test_acero_minimo_gobierna_con_momento_bajo():
    r = concreto.acero_flexion(10, 1.0, 0.40, 0.50, 21, 420)
    assert r["As"] == pytest.approx(0.0018 * 1.0 * 0.50 * 1e6)


def test_banda_central():
    assert concreto.fraccion_banda_central(2, 3) == pytest.approx(2 / 2.5)
    assert concreto.fraccion_banda_central(2, 2) == pytest.approx(1.0)


def test_seleccion_barras_respeta_limites():
    r = seleccionar_barras(1500, 2.0, 0.5)
    assert r["As_prov"] >= 1500
    assert 0.10 <= r["s"] <= r["s_max"]


@pytest.mark.parametrize("posicion, b0, alpha_s", [
    # c1 = c2 = 0.4, d = 0.4
    ("interna", 2 * (0.8 + 0.8), 40),
    ("borde", 0.8 + 2 * 0.6, 30),
    ("esquinera", 0.6 + 0.6, 20),
])
def test_perimetro_segun_posicion(posicion, b0, alpha_s):
    r = concreto.punzonamiento(300, 2, 2, 0.4, 0.4, 0.4, 21, posicion=posicion)
    assert r["b0"] == pytest.approx(b0)
    assert r["alpha_s"] == alpha_s


def test_columna_esquinera_resiste_menos_que_interna():
    i = concreto.punzonamiento(300, 2, 2, 0.4, 0.4, 0.4, 21, posicion="interna")
    e = concreto.punzonamiento(300, 2, 2, 0.4, 0.4, 0.4, 21, posicion="esquinera")
    assert e["phiVc"] < i["phiVc"]


def test_posicion_invalida():
    with pytest.raises(ValueError):
        concreto.punzonamiento(300, 2, 2, 0.4, 0.4, 0.4, 21, posicion="centro")
