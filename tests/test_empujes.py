"""Pruebas de presión lateral de tierras.

Valores calculados a mano con las expresiones de empujes/coeficientes.py
y empujes/presiones.py.
"""

import math

import pytest

from geotecnia_nsr10.empujes import (empuje_mononobe_okabe, empuje_rankine, k_reposo, ka_coulomb,
                                     ka_rankine, kae_mononobe_okabe, kp_rankine, presion_lateral)
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo


def test_coeficientes_rankine_y_reposo():
    # phi = 30: Ka = tan²(30) = 1/3, Kp = tan²(60) = 3, K0 = 1 - sen 30 = 0.5
    assert ka_rankine(30) == pytest.approx(1 / 3)
    assert kp_rankine(30) == pytest.approx(3.0)
    assert k_reposo(30) == pytest.approx(0.5)
    # OCR = 4: K0 = 0.5 * 4^0.5 = 1.0
    assert k_reposo(30, ocr=4) == pytest.approx(1.0)
    # relleno inclinado 10°: cos10 (cos10 - r)/(cos10 + r), r = sqrt(cos²10 - cos²30) -> 0.3495
    assert ka_rankine(30, alpha=10) == pytest.approx(0.3495, abs=1e-4)
    assert kp_rankine(30, alpha=10) > kp_rankine(30) * 0.8
    with pytest.raises(ValueError):
        ka_rankine(30, alpha=35)


def test_coulomb():
    # Sin fricción del muro, paramento vertical y relleno horizontal, Coulomb = Rankine
    assert ka_coulomb(30) == pytest.approx(1 / 3)
    # phi = 30, delta = 20: cos²30 / {cos20 [1 + sqrt(sen50 sen30 / cos20)]²} = 0.2973
    assert ka_coulomb(30, delta=20) == pytest.approx(0.2973, abs=1e-4)
    # paramento inclinado y relleno inclinado aumentan el empuje
    assert ka_coulomb(30, delta=20, theta=10, alpha=10) == pytest.approx(0.4376, abs=1e-4)


def test_mononobe_okabe():
    # phi = 30, kh = 0.2, kv = 0: psi = atan(0.2) = 11.31°
    # KAE = cos²(18.69) / {cos²(11.31) [1 + sqrt(sen30 sen18.69 / cos11.31)]²} = 0.4733
    assert kae_mononobe_okabe(30, kh=0.2) == pytest.approx(0.4733, abs=1e-4)
    # sin sismo coincide con Coulomb
    assert kae_mononobe_okabe(30, 0, 0, 20) == pytest.approx(ka_coulomb(30, 20))
    # empuje: H = 5 m, gamma = 18: PAE = 0.5*18*25*0.4733 = 106.5; Pa = 0.5*18*25/3 = 75.0
    r = empuje_mononobe_okabe(18, 5, 30, kh=0.2)
    assert r["PAE"] == pytest.approx(106.49, abs=0.01)
    assert r["Pa"] == pytest.approx(75.0)
    assert r["dPAE"] == pytest.approx(31.49, abs=0.01)
    # sismo demasiado fuerte para el relleno: phi - alpha - psi < 0
    with pytest.raises(ValueError):
        kae_mononobe_okabe(30, kh=0.7)


def test_empuje_arena_homogenea():
    # H = 6, gamma = 18, Ka = 1/3: Pa = 0.5*18*36/3 = 108 kN/m a H/3 = 2 m
    r = empuje_rankine(PerfilSuelo([Estrato(10, 18, phi=30)]), 6)
    assert r["P"] == pytest.approx(108.0, abs=1e-6)
    assert r["y"] == pytest.approx(2.0, abs=1e-3)


def test_empuje_con_nivel_freatico():
    # NF a 3 m, gamma_sat = 20: sigma'_h(3) = 18; sigma'_h(6) = (54 + 3*10.19)/3 = 28.19
    # P_suelo = 0.5*18*3 + (18 + 28.19)/2*3 = 96.285; P_agua = 0.5*29.43*3 = 44.145
    # brazo: M = 27*4 + 54*1.5 + 15.285*1 + 44.145*1 = 248.43 -> y = 248.43/140.43 = 1.769 m
    perfil = PerfilSuelo([Estrato(10, 18, gamma_sat=20, phi=30)], nivel_freatico=3)
    r = empuje_rankine(perfil, 6)
    assert r["P_suelo"] == pytest.approx(96.285, abs=1e-3)
    assert r["P_agua"] == pytest.approx(44.145, abs=1e-3)
    assert r["y"] == pytest.approx(1.769, abs=1e-3)


def test_empuje_arcilla_con_zona_de_traccion():
    # phi = 0, c = 10: sigma_h = gamma z - 2c; z0 = 2c/gamma = 1.111 m
    # Pa = 0.5 (18*6 - 20)(6 - 1.111) = 215.11 kN/m, aplicado a (6 - z0)/3 = 1.630 m
    r = empuje_rankine(PerfilSuelo([Estrato(10, 18, c=10)]), 6)
    assert r["P"] == pytest.approx(215.11, abs=0.01)
    assert r["y"] == pytest.approx(1.630, abs=1e-3)
    assert presion_lateral(PerfilSuelo([Estrato(10, 18, c=10)]), 0.5)["sigma_h_ef"] == 0.0


def test_empuje_con_sobrecarga_y_pasivo():
    perfil = PerfilSuelo([Estrato(10, 18, phi=30)])
    # sobrecarga 10 kPa: 108 + 10/3 * 6 = 128 kN/m
    assert empuje_rankine(perfil, 6, sobrecarga=10)["P"] == pytest.approx(128.0, abs=1e-6)
    # pasivo en 2 m: 0.5 * 18 * 4 * 3 = 108 kN/m
    assert empuje_rankine(perfil, 2, "pasivo")["P"] == pytest.approx(108.0, abs=1e-6)
    with pytest.raises(ValueError):
        presion_lateral(perfil, 1, "reposo")
    with pytest.raises(ValueError):
        empuje_rankine(perfil, 12)


def test_empuje_dos_estratos():
    # Arena 2 m (phi 30) sobre arcilla (c = 20, phi = 0), H = 5 m, sin NF
    # Arena: sigma_h de 0 a 12 -> 12 kN/m
    # Arcilla: sigma_h = 36 + 18(z-2) - 40 -> negativo hasta z = 2.222, luego crece a 50 en z = 5
    #   P = 0.5 * 50 * 2.778 = 69.44 kN/m
    perfil = PerfilSuelo([Estrato(2, 18, phi=30), Estrato(8, 18, c=20)])
    assert empuje_rankine(perfil, 5)["P"] == pytest.approx(12 + 0.5 * 50 * (5 - 2 - 4 / 18), abs=0.01)
    assert math.isclose(presion_lateral(perfil, 2.0)["K"], 1.0)  # en la frontera manda la arcilla


def test_sobrecarga_en_franja_das_7_8_y_7_9():
    # Das, Principles of Foundation Engineering (SI), ejemplos 7.8 y 7.9: a' = 2, b' = 1, q = 40, H = 6
    # P = 45.63 kN/m a z_barra = 3.96 m sobre la base. El libro redondea theta2 - theta1 a 17.11°;
    # con los ángulos exactos P = 45.61 kN/m
    from geotecnia_nsr10.empujes import SobrecargaFranja
    f = SobrecargaFranja(40, ancho=2, distancia=1)
    P, z = f.empuje(6)
    assert P == pytest.approx(45.607, abs=0.001)
    assert P == pytest.approx(45.63, abs=0.03)
    assert z == pytest.approx(3.96, abs=0.01)
    # integrando la Ec. 7.33 con el punto medio se obtiene lo mismo
    n = 4000
    zs = [(i + 0.5) * 6 / n for i in range(n)]
    P_num = sum(f.presion(x) for x in zs) * 6 / n
    assert P_num == pytest.approx(P, rel=1e-3)
    assert 6 - sum(f.presion(x) * x for x in zs) * 6 / n / P_num == pytest.approx(z, abs=0.01)
    # franja muy ancha pegada al muro: sigma = 2q/pi (pi/2) = q en toda la altura -> P = q H a H/2
    P, z = SobrecargaFranja(10, ancho=1e5).empuje(4)
    assert P == pytest.approx(40, rel=1e-3) and z == pytest.approx(2, abs=0.01)
    with pytest.raises(ValueError):
        SobrecargaFranja(10, ancho=0)
