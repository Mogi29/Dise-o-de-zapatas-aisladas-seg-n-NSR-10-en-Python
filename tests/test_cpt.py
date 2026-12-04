"""Pruebas del CPT (Robertson y Cabal, Guide to Cone Penetration Testing).
Los valores esperados se calcularon a mano con las ecuaciones del módulo."""

import math

import pytest

from geotecnia_nsr10.ensayos import (SondeoCPT, indice_ic, normalizar, qt_corregida, zona_sbt)
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo


def test_qt_corregida():
    # qt = qc + u2 (1 - a) = 800 + 300 * 0.2 = 860 kPa
    assert qt_corregida(800, 300, 0.8) == pytest.approx(860)
    assert qt_corregida(800) == 800
    with pytest.raises(ValueError):
        qt_corregida(800, 300, 1.5)


def test_arena_con_sigma_ef_igual_a_pa():
    # Sin NF, gamma = 20, z = 5: sigma_v = sigma'_v = 100 kPa = pa, así que Qtn no depende de n:
    # Qtn = (10100 - 100) / 100 = 100; Fr = 50 / 10000 * 100 = 0.5 %
    # Ic = sqrt((3.47 - 2)^2 + (log10 0.5 + 1.22)^2) = 1.7336 -> zona 6
    # phi = 17.6 + 11 * 2 = 39.6; Dr = sqrt(100 / 350) = 0.5345
    # E = 0.015 * 10^(0.55 * 1.7336 + 1.68) * 10000 = 64 503 kPa
    perfil = PerfilSuelo([Estrato(10, 20, phi=32)])
    f = SondeoCPT(perfil, [(5, 10100, 50)]).tabla()[0]
    assert f["Qtn"] == pytest.approx(100)
    assert f["Fr"] == pytest.approx(0.5)
    assert f["Ic"] == pytest.approx(1.7336, abs=1e-4)
    assert f["n"] == pytest.approx(0.381 * 1.73361 + 0.05 - 0.15, abs=1e-4)
    assert f["zona"] == 6
    assert f["phi"] == pytest.approx(39.6)
    assert f["Dr"] == pytest.approx(0.5345, abs=1e-4)
    assert f["E"] == pytest.approx(64503, rel=1e-4)
    assert f["su"] is None


def test_arcilla_bajo_el_nf():
    # gamma_sat = 18, NF en la superficie, z = 5: sigma_v = 90, u0 = 49.05, sigma' = 40.95 kPa
    # qt = 800 + 300 * 0.2 = 860; neta = 770; su = 770 / 14 = 55.0 kPa
    # OCR = 0.33 * 770 / 40.95 = 6.205; Bq = (300 - 49.05) / 770 = 0.3259
    perfil = PerfilSuelo([Estrato(10, 18, gamma_sat=18, c=40)], nivel_freatico=0)
    f = SondeoCPT(perfil, [(5, 800, 20, 300)]).tabla()[0]
    assert f["sigma_ef"] == pytest.approx(40.95)
    assert f["su"] == pytest.approx(55.0)
    assert f["OCR"] == pytest.approx(6.205, abs=1e-3)
    assert f["Bq"] == pytest.approx(0.3259, abs=1e-4)
    assert f["Ic"] >= 2.6 and f["phi"] is None
    # el exponente n es el punto fijo de la iteración
    n = min(0.381 * f["Ic"] + 0.05 * 40.95 / 100 - 0.15, 1.0)
    assert f["n"] == pytest.approx(n, abs=1e-5)
    assert f["Qtn"] == pytest.approx(7.70 * (100 / 40.95) ** n, rel=1e-6)


def test_n_limitado_a_uno_en_arcillas_profundas():
    # Ic alto: 0.381 Ic + 0.05 sigma'/pa - 0.15 > 1 -> n = 1 y Qtn = Qt1
    r = normalizar(qt=600, fs=30, sigma_v=200, sigma_ef=120)
    assert r["n"] == 1.0
    assert r["Qtn"] == pytest.approx(400 / 120)


def test_zonas_sbt():
    assert zona_sbt(1.2)[0] == 7
    assert zona_sbt(2.3)[0] == 5
    assert zona_sbt(3.0)[0] == 3
    assert zona_sbt(4.0)[0] == 2
    assert indice_ic(100, 0.5) == pytest.approx(math.sqrt(1.47 ** 2 + (math.log10(0.5) + 1.22) ** 2))


def test_errores():
    perfil = PerfilSuelo([Estrato(10, 20)])
    with pytest.raises(ValueError):
        SondeoCPT(perfil, [])
    with pytest.raises(ValueError):
        SondeoCPT(perfil, [(5, 50, 10)])  # qt menor que sigma_v
