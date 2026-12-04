"""Pruebas de estabilidad de taludes.

Referencias de validación:
- Taylor (1937), número de estabilidad para phi = 0 y círculos de pie:
  m = c / (F gamma H) = 0.261 (beta = 90°) y 0.191 (beta = 60°).
- Talud infinito en arena seca: FS = tan(phi) / tan(beta); un círculo muy
  tendido y superficial tiende a ese valor.
- Para phi = 0, FS = c * (longitud del arco) * R / (momento del peso),
  que se calcula aquí por integración independiente del área deslizante.
"""

import math

import pytest

from geotecnia_nsr10.suelo import Estrato, PerfilSuelo
from geotecnia_nsr10.taludes import (Circulo, Talud, buscar_circulo_critico, dovelas, fs_bishop,
                                     fs_fellenius)


def talud_arcilla(beta, H=10.0):
    return Talud(H, beta, PerfilSuelo([Estrato(30, 18, c=50)]))


def test_geometria():
    t = talud_arcilla(45)
    assert t.x_corona == pytest.approx(10.0)
    assert t.superficie(-3) == 0 and t.superficie(5) == pytest.approx(5.0) and t.superficie(20) == 10
    assert talud_arcilla(90).x_corona == 0.0


def test_phi_cero_coincide_con_integracion_exacta():
    # Un círculo de pie cualquiera sobre un corte de 60°
    t = talud_arcilla(60)
    c = Circulo(1.0, 14.0, math.hypot(1.0, 14.0))
    filas = dovelas(t, c, 40)
    xa = filas[0]["x"] - filas[0]["b"] / 2
    xb = filas[-1]["x"] + filas[-1]["b"] / 2
    # integración independiente: momento del peso y longitud del arco
    N, M = 20000, 0.0
    for i in range(N):
        x = xa + (xb - xa) * (i + 0.5) / N
        h = t.superficie(x) - c.base(x)
        if h > 0:
            M += 18 * h * (xb - xa) / N * (x - c.xc)
    arco = c.R * (math.asin((xb - c.xc) / c.R) - math.asin((xa - c.xc) / c.R))
    exacto = 50 * arco * c.R / M
    assert fs_fellenius(t, c, 40) == pytest.approx(exacto, rel=2e-3)
    # con phi = 0 Bishop y Fellenius son iguales
    assert fs_bishop(t, c, 40) == pytest.approx(fs_fellenius(t, c, 40), rel=1e-9)


@pytest.mark.parametrize("beta, m_taylor", [(90, 0.261), (60, 0.191)])
def test_numero_de_estabilidad_de_taylor(beta, m_taylor):
    r = buscar_circulo_critico(talud_arcilla(beta))
    m = 50 / (r["FS"] * 18 * 10)
    assert m == pytest.approx(m_taylor, rel=0.01)


def test_arena_seca_tiende_al_talud_infinito():
    # beta = 26.57° (2H:1V), phi = 30°: tan30 / 0.5 = 1.1547
    t = Talud(10, math.degrees(math.atan(0.5)), PerfilSuelo([Estrato(30, 18, phi=30)]))
    r = buscar_circulo_critico(t, "bishop")
    assert r["FS"] == pytest.approx(math.tan(math.radians(30)) / 0.5, rel=0.01)
    assert r["FS"] >= math.tan(math.radians(30)) / 0.5 * 0.999


def test_bishop_mayor_o_igual_que_fellenius_y_efecto_del_agua():
    seco = Talud(10, 30, PerfilSuelo([Estrato(30, 18, gamma_sat=20, c=10, phi=25)]))
    con_nf = Talud(10, 30, PerfilSuelo([Estrato(30, 18, gamma_sat=20, c=10, phi=25)],
                                       nivel_freatico=10))
    c = Circulo(2.0, 16.0, math.hypot(2.0, 16.0 + 3.0))  # círculo de base, 3 m bajo el pie
    assert fs_bishop(seco, c) >= fs_fellenius(seco, c)
    # la presión de poros bajo el pie reduce la resistencia
    assert fs_bishop(con_nf, c) < fs_bishop(seco, c)
    assert any(d["u"] > 0 for d in dovelas(con_nf, c))


def test_errores():
    with pytest.raises(ValueError):
        Talud(10, 95, PerfilSuelo([Estrato(30, 18, c=50)]))
    with pytest.raises(ValueError, match="nivel freático"):
        Talud(10, 30, PerfilSuelo([Estrato(30, 18, c=50)], nivel_freatico=5))
    with pytest.raises(ValueError, match="altura del talud"):
        Talud(10, 45, PerfilSuelo([Estrato(8, 18, c=10, phi=25)]))
    t = talud_arcilla(45)
    with pytest.raises(ValueError):
        dovelas(t, Circulo(50, 50, 1))  # no corta el talud
    with pytest.raises(ValueError):
        buscar_circulo_critico(t, "janbu")


def test_spencer():
    from geotecnia_nsr10.taludes import fs_spencer, spencer
    # phi = 0: los tres métodos coinciden (FS = suma c l / suma W sen a para cualquier theta)
    t0 = Talud(10, 45, PerfilSuelo([Estrato(20, 18, c=50)]))
    c0 = Circulo(5.0, 15.0, math.hypot(5.0, 15.0))
    assert fs_spencer(t0, c0) == pytest.approx(fs_bishop(t0, c0), rel=1e-6)
    assert fs_spencer(t0, c0) == pytest.approx(fs_fellenius(t0, c0), rel=1e-6)
    # suelo c-phi seco: con theta = 0 la ecuación de momentos de Spencer es la de Bishop
    # (la diferencia por dovela es W tan(phi) (cos² a - 1 + sen² a) = 0)
    t = Talud(10, 45, PerfilSuelo([Estrato(20, 18, c=10, phi=30)]))
    c = Circulo(-3.0, 16.5, math.hypot(-3.0, 16.5))
    r = spencer(t, c)
    assert r["FS_momentos_0"] == pytest.approx(fs_bishop(t, c), rel=1e-6)
    # en la solución se cumplen el equilibrio de fuerzas y el de momentos
    th, F = math.radians(r["theta"]), r["FS"]
    Q = []
    for d in dovelas(t, c):
        a, tg = d["alpha"], math.tan(math.radians(d["phi"]))
        m = max(math.cos(a - th) + math.sin(a - th) * tg / F, 0.2 if a < 0 else -math.inf)
        Q.append(((d["c"] * d["l"] + d["W"] * math.cos(a) * tg - F * d["W"] * math.sin(a)) / (F * m), a))
    escala = sum(abs(q) for q, _ in Q)
    assert abs(sum(q for q, _ in Q)) / escala < 1e-5
    assert abs(sum(q * math.cos(a - th) for q, a in Q)) / escala < 1e-5
    # Spencer queda muy cerca de Bishop en círculos (menos del 1 %) y theta es positivo
    assert F == pytest.approx(fs_bishop(t, c), rel=0.01) and 0 < r["theta"] < 60
    # la búsqueda con Spencer usa el círculo de Bishop
    b = buscar_circulo_critico(t, "bishop")
    s = buscar_circulo_critico(t, "spencer")
    assert s["circulo"] == b["circulo"] and s["FS"] == pytest.approx(fs_spencer(t, b["circulo"]))
