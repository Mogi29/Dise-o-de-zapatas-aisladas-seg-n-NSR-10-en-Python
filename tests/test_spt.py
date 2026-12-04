"""Pruebas de las correcciones y correlaciones del SPT.

Valores calculados a mano con las expresiones citadas en ensayos/spt.py.
"""

import pytest

from geotecnia_nsr10.ensayos import (SondeoSPT, densidad_relativa, factor_barras, factor_cn,
                                     modulo_arena, n1_60, n60, phi_hatanaka_uchida, su_stroud)
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo


@pytest.mark.parametrize("L, eta", [(0, 0.75), (3.9, 0.75), (4, 0.85), (5.9, 0.85),
                                    (6, 0.95), (9.9, 0.95), (10, 1.0), (30, 1.0)])
def test_factor_barras(L, eta):
    assert factor_barras(L) == eta


def test_n60():
    # N = 20, martillo de 45 % de eficiencia, barras de 5 m:
    # N60 = 20 * 45/60 * 0.85 = 12.75
    assert n60(20, eficiencia=45, eta_R=0.85) == pytest.approx(12.75)
    # martillo automático de 80 %: N60 = 20 * 80/60 = 26.67
    assert n60(20, eficiencia=80) == pytest.approx(26.667, abs=1e-3)


def test_n1_60_y_limite_de_cn():
    # sigma' = 50 kPa: CN = sqrt(100/50) = 1.4142; (N1)60 = 1.4142 * 12.75 = 18.03
    assert factor_cn(50) == pytest.approx(1.4142, abs=1e-4)
    assert n1_60(12.75, 50) == pytest.approx(18.03, abs=0.01)
    # sigma' = 20 kPa: sqrt(5) = 2.236 > 1.7 -> se limita a 1.7
    assert factor_cn(20) == pytest.approx(1.7)
    # sigma' = 400 kPa: CN = 0.5
    assert factor_cn(400) == pytest.approx(0.5)


def test_correlaciones():
    # (N1)60 = 18.03: phi = sqrt(20*18.03) + 20 = 38.99 grados; Dr = sqrt(18.03/60) = 0.548
    assert phi_hatanaka_uchida(18.03) == pytest.approx(38.99, abs=0.01)
    assert densidad_relativa(18.03) == pytest.approx(0.548, abs=0.001)
    assert densidad_relativa(80) == 1.0
    # su = 4.4 * 10 = 44 kPa
    assert su_stroud(10) == pytest.approx(44.0)
    # Es = 10 * 100 * 15 = 15000 kPa (arena limpia NC); con finos, 7500 kPa
    assert modulo_arena(15) == pytest.approx(15000)
    assert modulo_arena(15, "finos") == pytest.approx(7500)
    with pytest.raises(ValueError):
        modulo_arena(15, "grava")


@pytest.fixture
def sondeo():
    perfil = PerfilSuelo(
        [Estrato(6.0, gamma=18, gamma_sat=20, phi=30, nombre="Arena"),
         Estrato(6.0, gamma=17, gamma_sat=18, c=40, nombre="Arcilla")],
        nivel_freatico=2.0,
    )
    return SondeoSPT(perfil, golpes=[(7.0, 12), (3.0, 15), (1.5, 10)], eficiencia=45)


def test_sondeo_en_arena(sondeo):
    # z = 3 m: sigma' = 2*18 + 1*(20 - 9.81) = 46.19 kPa
    # barras = 3 + 1 = 4 m -> eta_R = 0.85; N60 = 15 * 0.75 * 0.85 = 9.5625
    # CN = sqrt(100/46.19) = 1.4714; (N1)60 = 14.07; phi = sqrt(281.4) + 20 = 36.77
    f = [f for f in sondeo.tabla() if f["z"] == 3.0][0]
    assert f["sigma_ef"] == pytest.approx(46.19)
    assert f["eta_R"] == 0.85
    assert f["N60"] == pytest.approx(9.5625)
    assert f["N1_60"] == pytest.approx(14.07, abs=0.01)
    assert f["phi"] == pytest.approx(36.77, abs=0.01)
    assert f["su"] is None


def test_sondeo_en_arcilla(sondeo):
    # z = 7 m, arcilla: barras de 8 m -> 0.95; N60 = 12 * 0.75 * 0.95 = 8.55; su = 4.4 * 8.55 = 37.6
    f = [f for f in sondeo.tabla() if f["z"] == 7.0][0]
    assert f["estrato"] == "Arcilla"
    assert f["N60"] == pytest.approx(8.55)
    assert f["su"] == pytest.approx(37.62)
    assert f["phi"] is None


def test_sondeo_ordenado_y_promedio(sondeo):
    assert [f["z"] for f in sondeo.tabla()] == [1.5, 3.0, 7.0]
    # N de campo promedio entre 1 y 4 m: (10 + 15) / 2
    assert sondeo.promedio("N", 1.0, 4.0) == pytest.approx(12.5)
    assert sondeo.promedio("N", 20, 30) is None
    assert "SONDEO SPT" in sondeo.resumen()


def test_datos_invalidos():
    with pytest.raises(ValueError):
        n60(-1)
    with pytest.raises(ValueError):
        n60(10, eficiencia=0)
    perfil = PerfilSuelo([Estrato(5, 18)])
    with pytest.raises(ValueError):
        SondeoSPT(perfil, golpes=[])
    with pytest.raises(ValueError):
        SondeoSPT(perfil, golpes=[(8.0, 10)])  # fuera del perfil


def test_perfil_interpretado(sondeo):
    # Arena (0 a 6 m): phi promedio de z = 1.5 y 3 m; arcilla (6 a 12 m): su de z = 7 m (37.62, arriba)
    from geotecnia_nsr10.ensayos import perfil_interpretado
    phis = [f["phi"] for f in sondeo.tabla() if f["phi"] is not None]
    perfil, tabla = perfil_interpretado(sondeo)
    arena, arcilla = perfil.estratos
    assert arena.phi == pytest.approx(sum(phis) / 2) and arena.c == 0
    assert arcilla.c == pytest.approx(37.62, abs=0.01) and arcilla.phi == 0
    assert [t["tipo"] for t in tabla] == ["granular", "fino"]
    # los pesos y el nivel freático no cambian
    assert perfil.esfuerzo_efectivo(10) == pytest.approx(sondeo.perfil.esfuerzo_efectivo(10))
    # un estrato sin ensayos conserva sus parámetros
    p2 = PerfilSuelo([Estrato(2, 18, phi=30), Estrato(3, 17, c=25)])
    _, t2 = perfil_interpretado(SondeoSPT(p2, golpes=[(1.0, 10)]))
    assert t2[1]["tipo"] == "sin lecturas" and t2[1]["c"] == 25
