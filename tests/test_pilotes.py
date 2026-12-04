"""Pruebas del módulo de pilotes.

Los ejemplos de Das son los ejemplos resueltos 11.1 a 11.5, 11.7, 11.10 y
11.11 del capítulo de pilotes de "Principles of Foundation Engineering"
(edición SI que está en ../libros). Errores del libro que las pruebas no
siguen:
- Ejemplo 11.1(b) (Vesić): el libro escribe sigma'_o = 139.96 kN/m2, pero su
  propia fórmula sigma'_o = (1 + 2 K0)/3 q' da 157.49 kN/m2 (la edición de
  2016, ejemplo 9.1 con otros datos, sí la aplica bien). Con el valor
  correcto Qp = 1738 kN en vez de 1559 kN.
- Ejemplo 11.10 (asentamiento): calcula se1 = 0.00353 m pero suma 3.35 mm,
  así que su total es 19.69 mm en vez de 19.82 mm.
Las soluciones exactas de la viga semi-infinita sobre resortes (Hetényi) y
del pilote rígido comprueban el cálculo por elementos finitos.
"""

import math

import pytest

from geotecnia_nsr10.pilotes import (Pilote, alfa_das, alfa_nsr10, analisis_lateral, asentamiento_pilote,
                                     capacidad_pilote, factor_lambda, friccion_spt, modulo_concreto,
                                     n_sigma_vesic, nq_meyerhof, punta_spt, repartir_carga)
from geotecnia_nsr10.suelo.perfil import Estrato, PerfilSuelo

# ---------------------------------------------------------------------------
# Geometría y factores
# ---------------------------------------------------------------------------


def test_geometria_del_pilote():
    c = Pilote(0.6, 12)
    assert c.Ap == pytest.approx(math.pi * 0.09)
    assert c.p == pytest.approx(math.pi * 0.6)
    assert c.I == pytest.approx(math.pi * 0.6 ** 4 / 64)
    assert c.z_punta == 12
    # concreto: Ec = 4700 raíz(f'c) MPa (NSR-10 C.8.5.1)
    assert c.Ep == pytest.approx(4700 * math.sqrt(21) * 1000)
    assert modulo_concreto(28) == pytest.approx(24.87e6, rel=1e-3)
    q = Pilote(0.4, 10, seccion="cuadrada", z_cabeza=1.5, material="acero")
    assert (q.Ap, q.p, q.I) == pytest.approx((0.16, 1.6, 0.4 ** 4 / 12))
    assert q.Ep == 200e6 and q.z_punta == 11.5
    h = Pilote(0.254, 25, area=0.0645, perimetro=1.016, inercia=123e-6, E=207e6)
    assert (h.Ap, h.p, h.I, h.Ep) == (0.0645, 1.016, 123e-6, 207e6)
    with pytest.raises(ValueError):
        Pilote(0.4, 0)
    with pytest.raises(ValueError):
        Pilote(0.4, 10, tipo="vibrado")


def test_nq_meyerhof_tabla_11_5():
    assert nq_meyerhof(20) == pytest.approx(12.4)
    assert nq_meyerhof(35) == pytest.approx(143.0)
    assert nq_meyerhof(45) == pytest.approx(930.0)
    # entre grados enteros se interpola en escala logarítmica
    assert nq_meyerhof(35.5) == pytest.approx(math.sqrt(143.0 * 168.0))
    with pytest.raises(ValueError):
        nq_meyerhof(18)


@pytest.mark.parametrize("phi, Irr, tabla", [(25, 10, 12.12), (25, 500, 57.06), (26, 100, 33.60),
                                             (35, 40, 53.67)])
def test_n_sigma_vesic_reproduce_tabla_11_7(phi, Irr, tabla):
    assert n_sigma_vesic(phi, Irr) == pytest.approx(tabla, abs=0.015)


def test_alfa_nsr10_ecuacion_h_4_7_3():
    assert alfa_nsr10(25) == pytest.approx(0.889, abs=1e-3)
    assert alfa_nsr10(50) == pytest.approx(0.618, abs=1e-3)
    assert alfa_nsr10(100) == pytest.approx(0.354, abs=1e-3)
    assert alfa_nsr10(10) == 1.0  # tope de 1.0
    assert alfa_nsr10(30) > alfa_nsr10(60) > alfa_nsr10(150)


def test_alfa_das_y_lambda():
    assert alfa_das(5) == 1.00 and alfa_das(30) == pytest.approx(0.82)
    assert alfa_das(50) == pytest.approx(0.68)  # entre 0.74 (0.4 pa) y 0.62 (0.6 pa)
    assert alfa_das(400) == pytest.approx(0.34)
    assert factor_lambda(30) == pytest.approx(0.136)
    assert factor_lambda(45) == pytest.approx(0.1225)
    assert factor_lambda(120) == pytest.approx(0.110)


# ---------------------------------------------------------------------------
# Punta
# ---------------------------------------------------------------------------

def arena_das_11_1():
    # pilote de concreto de 0.45 x 0.45 m, L = 15 m, arena con gamma = 17 y
    # phi' = 35°; Es = 250 pa (arena media, m = 250) para Vesić
    return (PerfilSuelo([Estrato(20, 17, phi=35, E=25000)]),
            Pilote(0.45, 15, seccion="cuadrada", tipo="hincado"))


def test_das_ejemplo_11_1_meyerhof():
    perfil, pilote = arena_das_11_1()
    r = capacidad_pilote(perfil, pilote)
    assert r.punta["Nq*"] == pytest.approx(143)
    assert r.punta["q'Nq*"] * pilote.Ap == pytest.approx(7384, rel=1e-3)
    assert r.punta["limitada"]
    assert r.Qp == pytest.approx(1014, rel=1e-3)
    assert any("ql" in a for a in r.avisos)


def test_das_ejemplo_11_1_vesic():
    perfil, pilote = arena_das_11_1()
    r = capacidad_pilote(perfil, pilote, metodo_punta="vesic")
    p = r.punta
    assert p["mu_s"] == pytest.approx(0.25)
    assert p["Delta"] == pytest.approx(0.006375)
    assert p["Ir"] == pytest.approx(56.0, rel=1e-3)
    assert p["Irr"] == pytest.approx(41.27, rel=1e-3)
    assert p["sigma'_o"] == pytest.approx(157.49, rel=1e-4)  # el libro escribe 139.96
    assert p["Nsigma*"] == pytest.approx(54.49, rel=1e-3)
    assert r.Qp == pytest.approx(1738, rel=1e-3)


def perfil_arcilla_das_11_2():
    # arcilla saturada, nivel freático a 5 m; pilote de tubo cerrado de 406 mm, L = 30 m
    perfil = PerfilSuelo([Estrato(5, 18, c=30), Estrato(5, 18, 18, c=30),
                          Estrato(20, 19.6, 19.6, c=100, ocr=2)], nivel_freatico=5)
    return perfil, Pilote(0.406, 30, tipo="hincado")


def test_das_ejemplo_11_2_punta_en_arcilla():
    perfil, pilote = perfil_arcilla_das_11_2()
    assert capacidad_pilote(perfil, pilote).Qp == pytest.approx(116.5, rel=1e-3)
    r = capacidad_pilote(perfil, pilote, metodo_punta="vesic")
    assert r.punta["Irr"] == 300  # 347 (100/100) - 33 = 314, con tope de 300
    assert r.punta["Nc*"] == pytest.approx(11.51, abs=0.01)
    assert r.Qp == pytest.approx(149.0, rel=1e-3)


def test_das_ejemplos_11_3_y_11_4_spt():
    pilote = Pilote(0.305, 15.2, seccion="cuadrada", tipo="hincado")
    assert punta_spt(24, pilote)["Qp"] == pytest.approx(893, rel=1e-3)
    assert punta_spt(24, pilote, "briaud")["Qp"] == pytest.approx(575.4, rel=1e-3)
    assert friccion_spt(15, pilote)["Qs"] == pytest.approx(556.2, rel=1e-3)
    assert friccion_spt(15, pilote, "briaud")["Qs"] == pytest.approx(911.1, rel=1e-3)
    bajo = Pilote(0.305, 15.2, seccion="cuadrada", tipo="hincado_bajo")
    assert friccion_spt(15, bajo)["f"] == pytest.approx(15.0)  # 0.01 pa N60


# ---------------------------------------------------------------------------
# Fuste
# ---------------------------------------------------------------------------

def test_das_ejemplo_11_5_friccion_en_arena():
    perfil, pilote = arena_das_11_1()
    r = capacidad_pilote(perfil, pilote, K=1.3, relacion_delta=0.8)
    assert r.z_critica == pytest.approx(6.75)
    assert [t["z_inf"] for t in r.tramos] == pytest.approx([6.75, 15])
    assert r.tramos[1]["f_sup"] == pytest.approx(79.3, abs=0.05)
    assert r.tramos[1]["f_inf"] == pytest.approx(r.tramos[1]["f_sup"])  # constante bajo L'
    assert r.Qs == pytest.approx(1659.36, rel=1e-3)


def test_das_ejemplo_11_7_friccion_en_arcilla():
    perfil, pilote = perfil_arcilla_das_11_2()
    assert capacidad_pilote(perfil, pilote, metodo_arcilla="alfa_das").Qs == pytest.approx(1538, rel=1e-3)
    assert capacidad_pilote(perfil, pilote, metodo_arcilla="lambda").Qs == pytest.approx(1727, rel=1e-3)
    beta = capacidad_pilote(perfil, pilote, metodo_arcilla="beta", phi_R=30)
    assert beta.Qs == pytest.approx(2670, rel=1e-3)
    # en arcilla la profundidad crítica no parte el fuste
    assert [t["z_inf"] for t in beta.tramos] == pytest.approx([5, 10, 30])
    assert beta.z_critica is None
    # alfa de la NSR-10: 0.823 en cu = 30 kPa y 0.354 en cu = 100 kPa
    nsr = capacidad_pilote(perfil, pilote)
    esperado = pilote.p * (alfa_nsr10(30) * 30 * 10 + alfa_nsr10(100) * 100 * 20)
    assert nsr.Qs == pytest.approx(esperado)


def test_friccion_nsr10_en_arena_con_nivel_freatico():
    # tan(delta') = 2/3 tan(phi') (NSR-10 Ec. H.4.7-2), K = K0 en un pilote
    # preexcavado y sigma'_v constante bajo 15 D = 7.5 m
    perfil = PerfilSuelo([Estrato(20, 18, 20, phi=30)], nivel_freatico=3)
    pilote = Pilote(0.5, 10)
    r = capacidad_pilote(perfil, pilote)
    s3, s75 = 54.0, 54.0 + 4.5 * (20 - 9.81)
    area = 3 * s3 / 2 + 4.5 * (s3 + s75) / 2 + 2.5 * s75
    esperado = pilote.p * 0.5 * (2 / 3) * math.tan(math.radians(30)) * area
    assert r.Qs == pytest.approx(esperado)
    assert [t["z_inf"] for t in r.tramos] == pytest.approx([3, 7.5, 10])
    # en un suelo c'-phi' se suma la adhesión 2/3 c' en todo el fuste
    perfil_c = PerfilSuelo([Estrato(20, 18, 20, c=15, phi=30)], nivel_freatico=3)
    r_c = capacidad_pilote(perfil_c, pilote, relacion_critica=15)
    assert r_c.Qs - r.Qs == pytest.approx(pilote.p * 10 * 15 * 2 / 3)
    assert any("2/3 c'" in a for a in r_c.avisos)
    # sin límite de profundidad crítica la fricción sigue creciendo
    assert capacidad_pilote(perfil, pilote, relacion_critica=None).Qs > r.Qs


def test_factores_de_seguridad_nsr10():
    perfil, pilote = arena_das_11_1()
    r = capacidad_pilote(perfil, pilote)
    assert (r.FS_punta, r.FS_fuste) == (3.0, 1.5)  # Tablas H.4.7-1 y H.2.4-1
    assert r.Q_adm == pytest.approx(r.Qp / 3 + r.Qs / 1.5)
    assert r.FS_global == pytest.approx(r.Qu / r.Q_adm)
    maxima = capacidad_pilote(perfil, pilote, condicion="maxima")
    assert (maxima.FS_punta, maxima.FS_fuste) == (2.5, 1.25)
    sismo = capacidad_pilote(perfil, pilote, condicion="sismo")
    assert (sismo.FS_punta, sismo.FS_fuste) == (1.5, 1.10)
    propio = capacidad_pilote(perfil, pilote, FS_punta=2.4, FS_fuste=1.2)
    assert propio.Q_adm == pytest.approx(r.Qp / 2.4 + r.Qs / 1.2)


def test_perfil_mixto_con_friccion_negativa():
    # 4 m de arcilla blanda que se consolida sobre arena; la arcilla carga
    # el pilote hacia abajo en vez de sostenerlo
    perfil = PerfilSuelo([Estrato(4, 16, 16, c=20, nombre="Arcilla blanda"),
                          Estrato(16, 19, 20, phi=32, nombre="Arena")], nivel_freatico=1)
    pilote = Pilote(0.4, 12)
    sin = capacidad_pilote(perfil, pilote)
    con = capacidad_pilote(perfil, pilote, z_neutro=4)
    Qn = pilote.p * alfa_nsr10(20) * 20 * 4
    assert con.Qn == pytest.approx(Qn)
    assert con.Qs == pytest.approx(sin.Qs - Qn)
    assert con.Qp == pytest.approx(sin.Qp)
    assert con.Q_adm_neta == pytest.approx(con.Q_adm - Qn)
    curva = con.curva_fuste()
    assert curva[0]["Q"] == 0 and curva[-1]["Q"] == pytest.approx(con.Qs - con.Qn)
    assert min(f["f"] for f in curva) < 0  # el tramo negativo se dibuja a la izquierda
    # punta en la arena: Meyerhof con phi' = 32°, limitada por ql
    assert con.estrato_punta == "Arena"
    assert con.punta["Nq*"] == pytest.approx(81.0)
    assert "Q_adm neta" in con.resumen()
    # cabeza bajo la superficie: el fuste arranca en z_cabeza
    abajo = capacidad_pilote(perfil, Pilote(0.4, 10, z_cabeza=2))
    assert abajo.tramos[0]["z_sup"] == 2 and abajo.tramos[-1]["z_inf"] == 12


def test_errores_de_entrada():
    perfil, pilote = arena_das_11_1()
    with pytest.raises(ValueError, match="alargue"):
        capacidad_pilote(perfil, Pilote(0.45, 25))
    with pytest.raises(ValueError, match="módulo E"):
        capacidad_pilote(PerfilSuelo([Estrato(20, 17, phi=35)]), pilote, metodo_punta="vesic")
    with pytest.raises(ValueError, match="lambda"):
        capacidad_pilote(perfil, pilote, metodo_arcilla="lambda")
    with pytest.raises(ValueError, match="phi_R"):
        capacidad_pilote(*perfil_arcilla_das_11_2(), metodo_arcilla="beta")
    with pytest.raises(ValueError, match="Vesić"):
        capacidad_pilote(PerfilSuelo([Estrato(20, 17, phi=15, c=10)]), pilote)
    with pytest.raises(ValueError, match="factores de seguridad"):
        capacidad_pilote(perfil, pilote, FS_punta=0)


# ---------------------------------------------------------------------------
# Asentamiento
# ---------------------------------------------------------------------------

def test_das_ejemplo_11_10_asentamiento():
    # pilote octogonal de concreto preesforzado, D = 356 mm, L = 21 m
    pilote = Pilote(0.356, 21, area=0.1045, perimetro=1.168, E=21e6, tipo="hincado")
    a = asentamiento_pilote(pilote, Qwp=152, Qws=350, Es=25e3, mu_s=0.35, xi=0.62)
    assert a.se1 == pytest.approx(0.00353, rel=2e-3)
    assert a.se2 == pytest.approx(0.0155, rel=5e-3)
    assert a.Iws == pytest.approx(4.69, abs=0.01)
    assert a.se3 == pytest.approx(0.00084, rel=1e-2)
    assert a.se == pytest.approx(0.01982, rel=1e-3)  # el libro suma 19.69 mm (ver arriba)
    assert repartir_carga(500, 300, 700) == pytest.approx((150, 350))


# ---------------------------------------------------------------------------
# Carga lateral
# ---------------------------------------------------------------------------

def perfil_h_das_11_11():
    # HP 250 x 85 de acero, L = 25 m, Ep = 207 GPa, Ip = 123e-6 m4
    return Pilote(0.254, 25, E=207e6, inercia=123e-6, material="acero", tipo="hincado_bajo")


def test_das_ejemplo_11_11_carga_lateral():
    pilote = perfil_h_das_11_11()
    r = analisis_lateral(pilote, H=53.59, nh=12000)
    assert r.T == pytest.approx(1.162, abs=1e-3)  # el libro redondea a 1.16 m
    assert r.clasificacion.startswith("largo")
    # con T = 1.16 m el libro obtiene 53.59 kN para 8 mm en la cabeza
    assert r.y_cabeza == pytest.approx(0.008, rel=1e-2)
    ana = r.solucion_analitica()
    assert r.y_cabeza == pytest.approx(ana["y_cabeza"], rel=5e-3)
    assert r.theta_cabeza == pytest.approx(ana["theta_cabeza"], rel=5e-3)
    Mmax, zM = r.M_max
    assert Mmax == pytest.approx(0.772 * 53.59 * r.T, rel=5e-3)
    assert zM / r.T == pytest.approx(1.35, abs=0.1)
    # parte b: el momento de fluencia My = 968.5e-6 x 248 000 = 240.2 kN·m se
    # alcanza con Qg = 268.2 kN
    assert analisis_lateral(pilote, H=268.2, nh=12000).M_max[0] == pytest.approx(240.2, rel=1e-2)


def test_matlock_reese_con_momento_y_cabeza_empotrada():
    pilote = perfil_h_das_11_11()
    m = analisis_lateral(pilote, H=0, M=50, nh=12000)
    assert m.y_cabeza == pytest.approx(m.solucion_analitica()["y_cabeza"], rel=5e-3)
    assert m.theta_cabeza == pytest.approx(m.solucion_analitica()["theta_cabeza"], rel=5e-3)
    e = analisis_lateral(pilote, H=50, nh=12000, cabeza="empotrada")
    ana = e.solucion_analitica()
    assert e.theta_cabeza == pytest.approx(0, abs=1e-12)
    assert e.y_cabeza == pytest.approx(ana["y_cabeza"], rel=5e-3)
    assert e.M_cabeza == pytest.approx(ana["M_cabeza"], rel=5e-3)
    assert e.M_cabeza < 0  # el dado se opone al giro


def test_viga_semi_infinita_hetenyi():
    pilote = perfil_h_das_11_11()
    kh, H, M = 20000, 100, 40
    k = kh * pilote.D
    b = (k / (4 * pilote.EI)) ** 0.25
    libre = analisis_lateral(pilote, H=H, kh=kh)
    assert libre.y_cabeza == pytest.approx(2 * H * b / k, rel=1e-5)
    assert libre.theta_cabeza == pytest.approx(-2 * H * b ** 2 / k, rel=1e-5)
    Mmax, zM = libre.M_max
    assert Mmax == pytest.approx(0.3224 * H / b, rel=1e-3)
    assert zM == pytest.approx(math.pi / (4 * b), abs=0.06)
    assert libre.cortante[0] == pytest.approx(H) and libre.momento[0] == pytest.approx(0, abs=1e-6)
    # la reacción del suelo equilibra la carga
    z, p = libre.z, libre.reaccion
    suma = sum((p[i] + p[i + 1]) / 2 * (z[i + 1] - z[i]) for i in range(len(z) - 1))
    assert suma == pytest.approx(H, rel=1e-3)
    empotrada = analisis_lateral(pilote, H=H, kh=kh, cabeza="empotrada")
    assert empotrada.y_cabeza == pytest.approx(H * b / k, rel=1e-5)
    assert empotrada.M_cabeza == pytest.approx(-H / (2 * b), rel=1e-5)
    momento = analisis_lateral(pilote, H=0, M=M, kh=kh)
    assert momento.y_cabeza == pytest.approx(2 * M * b ** 2 / k, rel=1e-5)
    assert momento.theta_cabeza == pytest.approx(-4 * M * b ** 3 / k, rel=1e-5)
    assert momento.momento[0] == pytest.approx(M, rel=1e-6)


def test_pilote_rigido_corto():
    # pilote casi rígido (beta L = 0.17) en suelo con k constante: si fuera
    # rígido del todo, y0 = 4 H / (k L) y el giro -6 H / (k L2)
    pilote = Pilote(1.0, 2.0, E=1e9)
    r = analisis_lateral(pilote, H=100, kh=10000)
    assert r.clasificacion.startswith("rígido")
    assert r.y_cabeza == pytest.approx(4 * 100 / (10000 * 2), rel=1e-3)
    assert r.theta_cabeza == pytest.approx(-6 * 100 / (10000 * 4), rel=1e-3)


def test_lateral_errores_y_tabla():
    pilote = perfil_h_das_11_11()
    with pytest.raises(ValueError):
        analisis_lateral(pilote, H=10)
    with pytest.raises(ValueError):
        analisis_lateral(pilote, H=10, nh=1000, kh=1000)
    r = analisis_lateral(pilote, H=10, k=lambda z: 5000 + 1000 * z)
    assert r.modelo == "funcion" and r.solucion_analitica() is None
    filas = r.tabla()
    assert filas[0]["z [m]"] == 0 and filas[-1]["z [m]"] == pytest.approx(25)
    assert "Desplazamiento de la cabeza" in r.resumen()
