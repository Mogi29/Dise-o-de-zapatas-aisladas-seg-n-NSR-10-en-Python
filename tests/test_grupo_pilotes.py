"""Pruebas de grupos de pilotes, del dado y del diseño estructural del pilote.

Ejemplos de Das, "Principles of Foundation Engineering" (edición SI que está
en ../libros), capítulo de pilotes: 11.18 (grupo en arcilla, bloque), 11.19
(asentamiento elástico del grupo) y 11.20 (consolidación del grupo). Las
eficiencias de la Tabla 11.17, el reparto de cargas, el dado y el pilote se
comprueban con cálculos a mano.

Diferencias con el libro:
- Ejemplo 11.18: Das toma alfa2 = 0.51 para cu/pa = 0.851, pero su Tabla
  11.10 interpolada da 0.525 (0.54 en 0.8 y 0.48 en 1.0). Por eso la suma de
  los pilotes da 14 297 kN en vez de 14 011 kN.
- Ejemplo 11.18: Das lee Nc* = 8.75 en la Figura 11.41; la figura
  digitalizada da 8.73. Con Nc* = 8.75 el bloque da los 19 217 kN del libro.
- Ejemplo 11.19: usa se = 19.69 mm del ejemplo 11.10, que tiene un error de
  suma (el valor correcto es 19.82 mm; ver tests/test_pilotes.py).
"""

import math

import pytest

from geotecnia_nsr10.pilotes import (GrupoPilotes, Pilote, asentamiento_grupo_cpt, asentamiento_grupo_meyerhof,
                                     asentamiento_grupo_vesic, asentamiento_pilote, capacidad_grupo,
                                     capacidad_pilote, cargas_en_pilotes, cargas_por_pilote, consolidacion_grupo,
                                     disenar_dado, disenar_pilote, eficiencia_bloque, eficiencia_converse_labarre,
                                     eficiencia_los_angeles, eficiencia_seiler_keeney, eficiencias,
                                     fraccion_cortante, nc_bloque)
from geotecnia_nsr10.pilotes.dado import distancia_a_rectangulo
from geotecnia_nsr10.suelo.perfil import Estrato, PerfilSuelo
from geotecnia_nsr10.superficiales.diseno import Cargas, Columna, Materiales


def perfil_das_11_18():
    # dos arcillas saturadas, nivel freático en la superficie; la segunda se
    # alarga bajo la punta para que el perfil la cubra
    return PerfilSuelo([Estrato(4.57, 17.6, 17.6, c=50.3, phi=0, nombre="Arcilla 1"),
                        Estrato(13.72 + 5, 19.02, 19.02, c=85.1, phi=0, nombre="Arcilla 2")],
                       nivel_freatico=0.0)


def grupo_das_11_18():
    # 3 x 4 pilotes cuadrados de 356 mm, s = 889 mm, L = 18.29 m
    return GrupoPilotes(Pilote(0.356, 18.29, "cuadrada", "hincado"), 4, 3, 0.889)


def perfil_arena():
    return PerfilSuelo([Estrato(20, 18.0, 20.0, phi=32, nombre="Arena")], nivel_freatico=3.0)


# ---------------------------------------------------------------------------
# Geometría y eficiencia
# ---------------------------------------------------------------------------

def test_geometria_del_grupo_das_11_18():
    g = grupo_das_11_18()
    assert g.n == 12
    assert g.Lg == pytest.approx(3 * 0.889 + 0.356)  # 3.023 m
    assert g.Bg == pytest.approx(2 * 0.889 + 0.356)  # 2.134 m
    assert g.perimetro_bloque == pytest.approx(2 * (3.023 + 2.134))
    xs = sorted({round(x, 6) for x, _ in g.posiciones})
    assert xs == pytest.approx([-1.3335, -0.4445, 0.4445, 1.3335])
    assert g.posiciones[0] == pytest.approx((-1.3335, -0.889))  # x varía primero


def test_grupo_invalido():
    pil = Pilote(0.4, 10)
    with pytest.raises(ValueError):
        GrupoPilotes(pil, 1, 1, 1.2)  # un solo pilote
    with pytest.raises(ValueError):
        GrupoPilotes(pil, 2, 2, 0.4)  # se tocan
    with pytest.raises(ValueError):
        GrupoPilotes(pil, 2.5, 2, 1.2)


def test_eficiencias_tabla_11_17_a_mano():
    # 3 x 3, D = 0.4 m, s = 1.2 m
    n1 = n2 = 3
    D, s = 0.4, 1.2
    theta = math.degrees(math.atan(D / s))  # 18.435°
    assert eficiencia_converse_labarre(n1, n2, D, s) == pytest.approx(1 - 12 / 810 * theta)  # 0.7269
    assert eficiencia_converse_labarre(n1, n2, D, s) == pytest.approx(0.72689, abs=1e-5)
    la = 1 - D / (math.pi * s * 9) * (6 + 6 + math.sqrt(2) * 4)
    assert eficiencia_los_angeles(n1, n2, D, s) == pytest.approx(la)
    assert la == pytest.approx(0.79184, abs=1e-5)
    s_pie = s / 0.3048  # 3.937 pies
    sk = 1 - 11 * s_pie / (7 * (s_pie ** 2 - 1)) * 4 / 5 + 0.3 / 6
    assert eficiencia_seiler_keeney(n1, n2, s) == pytest.approx(sk)
    assert sk == pytest.approx(0.70866, abs=1e-5)
    # Das, Ec. 11.118 con p = pi D
    assert eficiencia_bloque(n1, n2, D, s, math.pi * D) == pytest.approx((2 * 4 * 1.2 + 1.6) / (math.pi * 0.4 * 9))
    with pytest.raises(ValueError):
        eficiencia_seiler_keeney(2, 2, 0.30)  # menos de 1 pie


def test_eficiencias_del_grupo_y_limite():
    g = GrupoPilotes(Pilote(0.4, 12), 3, 3, 1.2)
    e = eficiencias(g)
    assert e["converse_labarre"] == pytest.approx(0.72689, abs=1e-5)
    # con separación grande el bloque simplificado pasa de 1 y se limita
    r = capacidad_grupo(perfil_arena(), GrupoPilotes(Pilote(0.4, 12), 2, 2, 2.0), "bloque")
    assert r.eficiencias["bloque"] > 1
    assert r.eta == 1.0
    assert any("se limitó a 1" in a for a in r.avisos)


# ---------------------------------------------------------------------------
# Nc* del bloque (Figura 11.41 de Das, digitalizada)
# ---------------------------------------------------------------------------

def test_nc_bloque():
    assert nc_bloque(0, 1) == pytest.approx(6.26)
    assert nc_bloque(5, 1) == pytest.approx(9.0)
    assert nc_bloque(12, 1) == pytest.approx(9.0)  # las curvas son planas después de 5
    assert nc_bloque(1, 2) == pytest.approx(7.16)
    assert nc_bloque(5, 1e9) == pytest.approx(7.65, abs=1e-6)
    assert nc_bloque(5, 1.5) == pytest.approx((9.0 + 8.36) / 2)  # lineal en Lg/Bg
    assert nc_bloque(5, 6) == pytest.approx(7.65 + (8.08 - 7.65) * 3 / 6)  # lineal en Bg/Lg
    assert nc_bloque(2.5, 0.5) == nc_bloque(2.5, 2)  # simétrica
    # Das 11.18: L/Bg = 8.57, Lg/Bg = 1.42 -> el libro lee 8.75
    assert nc_bloque(18.29 / 2.134, 3.023 / 2.134) == pytest.approx(8.75, abs=0.03)


# ---------------------------------------------------------------------------
# Capacidad del grupo
# ---------------------------------------------------------------------------

def test_das_ejemplo_11_18_grupo_en_arcilla():
    perfil, g = perfil_das_11_18(), grupo_das_11_18()
    ind = capacidad_pilote(perfil, g.pilote, metodo_arcilla="alfa_das", FS_punta=4, FS_fuste=4)
    assert ind.Qp == pytest.approx(9 * 85.1 * 0.356 ** 2)  # 97.07 kN
    a1 = 0.74 - (0.503 - 0.4) / 0.2 * 0.12  # 0.678 (el libro: 0.68)
    a2 = 0.54 - (0.851 - 0.8) / 0.2 * 0.06  # 0.525 (el libro: 0.51)
    p = 4 * 0.356
    suma = 12 * (9 * 0.356 ** 2 * 85.1 + a1 * p * 50.3 * 4.57 + a2 * p * 85.1 * 13.72)
    r = capacidad_grupo(perfil, g, "ninguna", individual=ind)
    assert r.criterios[0]["Qu"] == pytest.approx(suma, rel=1e-3)  # 14 297 kN (libro 14 011)
    # bloque: Lg Bg cu(p) Nc* + 2 (Lg + Bg) (cu1 L1 + cu2 L2)
    fuste = 2 * (3.023 + 2.134) * (50.3 * 4.57 + 85.1 * 13.72)  # 14 413 kN
    assert r.bloque["Q_fuste"] == pytest.approx(fuste, rel=1e-4)
    assert r.bloque["Nc"] == pytest.approx(8.73, abs=0.01)
    assert r.bloque["Qu"] == pytest.approx(19208, rel=1e-3)
    r875 = capacidad_grupo(perfil, g, "ninguna", individual=ind, Nc=8.75)
    assert r875.bloque["Qu"] == pytest.approx(19217, rel=2e-4)  # el valor del libro
    # gobierna la suma de los pilotes; Das: Q_adm = suma / FS con FS = 4
    assert r.gobierna["clave"] == "suma"
    assert r.Qu == pytest.approx(suma, rel=1e-3)
    assert r.Q_adm == pytest.approx(suma / 4, rel=1e-3)  # 3574 kN (libro 3503)
    assert r.Q_adm_pilote == pytest.approx(r.Q_adm / 12)


def test_grupo_en_arena_gobierna_la_eficiencia():
    perfil = perfil_arena()
    g = GrupoPilotes(Pilote(0.4, 12), 3, 3, 1.2)
    ind = capacidad_pilote(perfil, g.pilote)
    r = capacidad_grupo(perfil, g, "converse_labarre", individual=ind)
    eta = eficiencia_converse_labarre(3, 3, 0.4, 1.2)
    crit = {c["clave"]: c for c in r.criterios}
    assert crit["suma"]["Q_adm"] == pytest.approx(9 * ind.Q_adm)
    assert crit["eficiencia"]["Q_adm"] == pytest.approx(eta * 9 * ind.Q_adm)
    # en arena el bloque usa la fricción unitaria y la qp del pilote: es mucho mayor
    assert r.bloque["Q_fuste"] == pytest.approx(ind.Qs * g.perimetro_bloque / g.pilote.p)
    assert r.bloque["Q_base"] == pytest.approx(g.Lg * g.Bg * ind.punta["qp"])
    assert r.bloque["Nc"] is None
    assert r.gobierna["clave"] == "eficiencia"
    assert r.Q_adm == pytest.approx(eta * 9 * ind.Q_adm)
    # los mismos resultados si capacidad_grupo calcula el pilote individual
    r2 = capacidad_grupo(perfil, g, "converse_labarre")
    assert r2.Q_adm == pytest.approx(r.Q_adm)
    assert "CAPACIDAD DEL GRUPO" in r.resumen()


def test_grupo_con_friccion_negativa_y_separacion_corta():
    perfil = PerfilSuelo([Estrato(4, 16, 16.5, c=20, phi=0, nombre="Arcilla blanda"),
                          Estrato(16, 18, 20, phi=34, nombre="Arena")], nivel_freatico=1.0)
    g = GrupoPilotes(Pilote(0.5, 14), 2, 3, 1.0)  # s = 2 D
    r = capacidad_grupo(perfil, g, "los_angeles", z_neutro=4.0)
    assert r.individual.Qn > 0
    assert r.Qn == pytest.approx(6 * r.individual.Qn)
    assert r.Q_adm_neta == pytest.approx(r.Q_adm - r.Qn)
    # el bloque no cuenta resistencia en la zona de fricción negativa
    assert all(t["z_sup"] >= 4.0 - 1e-9 for t in r.bloque["tramos"])
    assert any("2.5 D" in a for a in r.avisos)


def test_metodo_de_eficiencia_desconocido():
    with pytest.raises(ValueError):
        capacidad_grupo(perfil_arena(), GrupoPilotes(Pilote(0.4, 12), 2, 2, 1.2), "otro")


# ---------------------------------------------------------------------------
# Reparto de la carga
# ---------------------------------------------------------------------------

def test_cargas_en_pilotes_dado_rigido():
    # 3 x 2 pilotes, s = 1.5: x = -1.5, 0, 1.5 e y = -0.75, 0.75
    g = GrupoPilotes(Pilote(0.4, 10), 3, 2, 1.5)
    P = cargas_en_pilotes(g, 1800, Mx=270, My=135)
    # suma x^2 = 9, suma y^2 = 3.375: 300 +- 270(1.5)/9 +- 135(0.75)/3.375 = 300 +- 45 +- 30
    assert max(P) == pytest.approx(375)
    assert min(P) == pytest.approx(225)
    assert P[1] == pytest.approx(300 - 30)  # pilote 2: x = 0, y = -0.75
    assert sum(P) == pytest.approx(1800)
    with pytest.raises(ValueError):
        cargas_en_pilotes(GrupoPilotes(Pilote(0.4, 10), 1, 3, 1.5), 900, Mx=50)  # una fila en x


def test_cargas_por_pilote_con_peso_del_dado():
    g = GrupoPilotes(Pilote(0.4, 10), 2, 2, 1.2)
    filas = cargas_por_pilote(g, Cargas(800, 400, MxD=120), peso_dado=40)
    assert [f["pilote"] for f in filas] == [1, 2, 3, 4]
    # D = 840/4 +- 120(0.6)/(4 x 0.36) = 210 +- 50; L = 100
    assert filas[1]["D"] == pytest.approx(260)
    assert filas[0]["D"] == pytest.approx(160)
    assert filas[1]["servicio"] == pytest.approx(360)


# ---------------------------------------------------------------------------
# Asentamiento del grupo
# ---------------------------------------------------------------------------

def test_das_ejemplo_11_19_vesic():
    # 3 x 4 pilotes del ejemplo 11.10, s = 3 D: Bg = 7 D = 2.492 m
    g = GrupoPilotes(Pilote(0.356, 21, area=0.1045, perimetro=1.168, E=21e6, tipo="hincado"), 4, 3, 3 * 0.356)
    assert g.Bg == pytest.approx(2.492)
    assert asentamiento_grupo_vesic(0.01969, g.Bg, 0.356) == pytest.approx(0.05209, rel=1e-3)  # libro
    se = asentamiento_pilote(g.pilote, Qwp=152, Qws=350, Es=25e3, mu_s=0.35, xi=0.62).se  # 19.82 mm
    assert asentamiento_grupo_vesic(se, g.Bg, 0.356) == pytest.approx(math.sqrt(7) * 0.01982, rel=1e-3)


def test_asentamiento_grupo_meyerhof_y_cpt_a_mano():
    Lg, Bg = 3 * 1.068 + 0.356, 2 * 1.068 + 0.356  # 3.56 x 2.492 m
    q = 6024 / (Lg * Bg)  # 679 kPa
    m = asentamiento_grupo_meyerhof(6024, Lg, Bg, 21, 25)
    assert m["q"] == pytest.approx(q)
    assert m["I"] == 0.5  # 1 - 21/(8 x 2.492) < 0.5
    assert m["sg"] == pytest.approx(0.96 * q * math.sqrt(Bg) * 0.5 / 25 / 1000)  # 20.6 mm
    assert asentamiento_grupo_meyerhof(6024, Lg, Bg, 8, 25)["I"] == pytest.approx(1 - 8 / (8 * Bg))
    c = asentamiento_grupo_cpt(6024, Lg, Bg, 21, 15000)
    assert c["sg"] == pytest.approx(q * Bg * 0.5 / (2 * 15000))  # 28.2 mm
    with pytest.raises(ValueError):
        asentamiento_grupo_meyerhof(6024, Lg, Bg, 21, 0)


def test_das_ejemplo_11_20_consolidacion():
    perfil = PerfilSuelo([
        Estrato(2, 16.2, nombre="Arena"),
        Estrato(16, 18.0, 18.0, c=40, Cc=0.3, e0=0.82, nombre="Arcilla 1"),
        Estrato(4, 18.9, 18.9, c=60, Cc=0.2, e0=0.7, nombre="Arcilla 2"),
        Estrato(2, 19.0, 19.0, c=70, Cc=0.25, e0=0.75, nombre="Arcilla 3"),
    ], nivel_freatico=2.0)
    # pilotes de 15 m con la cabeza a 1 m: la carga empieza a 1 + 10 = 11 m
    c = consolidacion_grupo(perfil, 2000, 3.3, 2.2, z_cabeza=1.0, L=15.0)
    assert c["z_inicio"] == pytest.approx(11.0)
    f1, f2, f3 = c["filas"]
    assert f1["H"] == pytest.approx(7.0)
    assert f1["sigma0"] == pytest.approx(134.8, abs=0.05)
    assert f1["dsigma"] == pytest.approx(51.6, abs=0.05)
    assert f1["S"] == pytest.approx(0.1624, abs=1e-4)
    assert f2["sigma0"] == pytest.approx(181.62, abs=0.01)
    assert f2["dsigma"] == pytest.approx(14.52, abs=0.01)
    assert f2["S"] == pytest.approx(0.0157, abs=1e-4)
    assert f3["sigma0"] == pytest.approx(208.99, abs=0.01)
    assert f3["S"] == pytest.approx(0.0054, abs=1e-4)
    assert c["Sc"] == pytest.approx(0.1835, abs=2e-4)  # libro: 183.5 mm
    # por subcapas el cálculo es más fino y da más asentamiento en la capa gruesa de arriba
    assert consolidacion_grupo(perfil, 2000, 3.3, 2.2, 1.0, 15.0, espesor_subcapa=0.5)["Sc"] > c["Sc"]
    with pytest.raises(ValueError):
        consolidacion_grupo(perfil, 2000, 3.3, 2.2, 1.0, 40.0)


# ---------------------------------------------------------------------------
# Dado
# ---------------------------------------------------------------------------

def test_fraccion_cortante_c_15_5_4():
    dp = 0.5
    assert fraccion_cortante(0.25, dp) == 1.0
    assert fraccion_cortante(0.40, dp) == 1.0
    assert fraccion_cortante(-0.25, dp) == 0.0
    assert fraccion_cortante(0.0, dp) == 0.5
    assert fraccion_cortante(0.1, dp) == pytest.approx(0.7)
    assert distancia_a_rectangulo(1.0, 0.0, 1.0, 1.0) == pytest.approx(0.5)
    assert distancia_a_rectangulo(0.8, 0.8, 1.0, 1.0) == pytest.approx(math.hypot(0.3, 0.3))
    assert distancia_a_rectangulo(0.1, 0.3, 1.0, 1.0) == pytest.approx(-0.2)


def test_dado_2x2_a_mano():
    # 4 pilotes de 0.50 m a 1.50 m, columna de 0.50 m, PD = 1200, PL = 600, f'c = 28
    g = GrupoPilotes(Pilote(0.5, 15), 2, 2, 1.5)
    r = disenar_dado(g, Columna(0.5, 0.5), Cargas(1200, 600), Materiales(fc=28))
    assert (r.B, r.L) == pytest.approx((2.5, 2.5))  # 1.5 + 2 x 0.5
    assert r.h == pytest.approx(0.65)
    d = 0.65 - 0.15 - 0.0191  # se supone barra #6
    assert r.d == pytest.approx(d)
    raiz = math.sqrt(28) * 1000
    # punzonamiento: los cuatro pilotes están por fuera de la sección a d/2 -> Vu = 2400
    pc = r.punzonamiento_columna
    b0 = 4 * (0.5 + d)
    assert pc["Vu"] == pytest.approx(4 * (1.2 * 1200 + 1.6 * 600) / 4)
    assert pc["phiVc"] == pytest.approx(0.75 * 0.33 * raiz * b0 * d)
    # con h = 0.60 no cumple, por eso h = 0.65 es la menor
    d60 = 0.60 - 0.15 - 0.0191
    assert 0.75 * 0.33 * raiz * 4 * (0.5 + d60) * d60 < 2400
    # cortante en una dirección: sección a 0.25 + d; pilotes a 0.75 -> fracción 0.5 + (0.75 - 0.25 - d)/0.5
    frac = 0.5 + (0.75 - 0.25 - d) / 0.5
    assert r.cortante_x["Vu"] == pytest.approx(2 * 600 * frac)
    assert r.cortante_x["phiVc"] == pytest.approx(0.75 * 0.17 * raiz * 2.5 * d)
    # flexión en la cara: 2 x 600 x (0.75 - 0.25) = 600 kN·m
    assert r.flexion_x["Mu"] == pytest.approx(600)
    assert r.flexion_y["Mu"] == pytest.approx(600)
    assert r.refuerzo_x["As_prov"] >= r.flexion_x["As"]
    assert r.peso == pytest.approx(24 * 2.5 * 2.5 * 0.65)
    assert r.banda is None
    assert r.cumple
    assert "DADO SOBRE PILOTES" in r.resumen()


def test_dado_3x3_con_momento_y_anclaje_del_pilote():
    g = GrupoPilotes(Pilote(0.4, 12, "cuadrada", "hincado", fc=28), 3, 3, 1.2)
    cargas = Cargas(2500, 1000, MxD=150, MxL=80)
    r = disenar_dado(g, Columna(0.6, 0.6), cargas, Materiales(fc=28), barra_pilote="#6")
    # reacción máxima con 1.2D + 1.6L: 4600/9 + (1.2 x 150 + 1.6 x 80)(1.2)/(6 x 1.44)
    Pu, Mu = 1.2 * 2500 + 1.6 * 1000, 1.2 * 150 + 1.6 * 80
    assert max(r.reacciones["1.2D+1.6L"]) == pytest.approx(Pu / 9 + Mu * 1.2 / (6 * 1.44))
    # el pilote más exigido a punzonamiento es una esquina del lado cargado
    pp = r.punzonamiento_pilote
    assert pp["posicion"] == "de esquina" and pp["alpha_s"] == 20
    assert pp["pilote"] in (3, 9)
    # flexión: tres pilotes a x = 1.2 con brazo 1.2 - 0.3
    R = r.reacciones["1.2D+1.6L"]
    assert r.flexion_x["Mu"] == pytest.approx((R[2] + R[5] + R[8]) * 0.9)
    a = r.anclaje_pilote
    assert a["disponible"] == pytest.approx(r.h - 0.10 - 0.075)
    assert a["cumple"]
    assert r.cumple


def test_dado_rectangular_lleva_banda():
    g = GrupoPilotes(Pilote(0.4, 12), 3, 2, 1.2)
    r = disenar_dado(g, Columna(0.5, 0.4), Cargas(1500, 600), Materiales(fc=28))
    assert r.B > r.L
    assert r.banda is not None
    assert r.banda["fraccion"] == pytest.approx(2 / (r.B / r.L + 1))
    assert [f["marca"] for f in r.despiece] == ["X", "Y1", "Y2"]


def test_dado_de_una_fila_sin_anclaje_transversal():
    # dos pilotes en x: en y no hay pilotes por fuera de la columna, así que las barras paralelas a y son
    # de cuantía mínima y no tienen tracción que anclar (con L = 1.0 m no caben ld ni ldh)
    g = GrupoPilotes(Pilote(0.5, 16), 2, 1, 1.5)
    r = disenar_dado(g, Columna(0.5, 0.5), Cargas(500, 200), Materiales(fc=28))
    assert (r.B, r.L) == pytest.approx((2.5, 1.0))
    assert r.flexion_y["Mu"] == 0
    assert r.flexion_x["Mu"] == pytest.approx((1.2 * 500 + 1.6 * 200) / 2 * (0.75 - 0.25))  # un pilote por cara
    transversales = [f for f in r.despiece if f["marca"].startswith("Y")]
    assert transversales and all(f["anclaje"]["tipo"] == "no requerido" and f["forma"] == "recta"
                                 for f in transversales)
    x = next(f for f in r.despiece if f["marca"] == "X")
    assert x["anclaje"]["tipo"] in ("recta", "gancho 90°")
    assert r.cumple
    assert "no requerido" in r.resumen()


def test_dado_datos_invalidos():
    g = GrupoPilotes(Pilote(0.5, 15), 2, 2, 1.5)
    with pytest.raises(ValueError):
        disenar_dado(g, Columna(3.0, 0.5), Cargas(1200, 600))  # la columna no cabe
    with pytest.raises(ValueError):
        disenar_dado(g, Columna(0.5, 0.5), Cargas(1200, 600), borde=0.30)  # borde < D/2 + 7.5 cm
    with pytest.raises(ValueError):
        disenar_dado(g, Columna(0.5, 0.5), Cargas(1200, 600), recubrimiento=0.10, empotramiento=0.10)


# ---------------------------------------------------------------------------
# Pilote (C.15.11)
# ---------------------------------------------------------------------------

def test_pilote_vaciado_dmo_a_mano():
    pil = Pilote(0.5, 15, fc=21)
    cargas = [{"D": 324.375, "L": 150.0}, {"D": 300.0, "L": 140.0}]
    r = disenar_pilote(pil, cargas, disipacion="DMO")
    Ag = math.pi * 0.25 ** 2
    c2, c3 = r.chequeos[0], r.chequeos[1]
    assert c2["valor"] == pytest.approx(474.375)
    assert c2["limite"] == pytest.approx(0.25 * 21000 * Ag)  # 1030.8 kN
    assert c3["valor"] == pytest.approx(1.2 * 324.375 + 1.6 * 150)
    assert c3["limite"] == pytest.approx(0.35 * 21000 * Ag)
    assert r.rho_min == 0.005  # Tabla C.15.11-1, DMO
    assert r.As_min == pytest.approx(0.005 * Ag * 1e6)  # 982 mm2
    assert r.refuerzo["barra"] == "#5" and r.refuerzo["n"] == 5  # 5 x 199 = 995 mm2
    assert r.longitud_refuerzo == pytest.approx(7.5)  # mitad superior, no menos de 6 m
    assert r.estribos["barra"] == "#3"
    assert r.estribos["s_cabeza"] == pytest.approx(0.075)
    assert r.estribos["zona_cabeza"] == pytest.approx(1.20)
    assert r.estribos["s_resto"] == pytest.approx(16 * 0.0159)
    Ast = 995
    assert r.phiPn_max == pytest.approx(0.75 * 0.65 * (0.85 * 21000 * (Ag - Ast / 1e6) + 420 * Ast / 1000))
    assert r.cumple


def test_pilote_vaciado_dmi_y_prefabricado():
    pil = Pilote(0.4, 15, fc=21)
    cargas = [{"D": 200.0, "L": 80.0}]
    dmi = disenar_pilote(pil, cargas, disipacion="DMI")
    assert dmi.rho_min == 0.0025
    assert dmi.refuerzo["n"] == 4  # mínimo 4 barras
    assert dmi.longitud_refuerzo == pytest.approx(5.0)  # tercio superior, no menos de 4 m
    assert dmi.estribos["barra"] == "#2" and dmi.estribos["s_cabeza"] == pytest.approx(0.10)
    pre = disenar_pilote(Pilote(0.4, 15, "cuadrada", "hincado", fc=28), cargas, construccion="prefabricado")
    assert pre.rho_min == 0.01
    assert pre.refuerzo["n"] % 4 == 0
    assert pre.longitud_refuerzo == pytest.approx(15)
    # f'c de 17.5 no alcanza para un prefabricado (21 MPa)
    malo = disenar_pilote(Pilote(0.4, 15, "cuadrada", fc=17.5), cargas, construccion="prefabricado")
    assert not malo.cumple


def test_pilote_con_sismo_y_levantamiento():
    pil = Pilote(0.5, 15, fc=21)
    cargas = [{"D": 400.0, "L": 150.0}, {"D": 120.0, "L": 60.0}]
    r = disenar_pilote(pil, cargas, E=320, disipacion="DES")
    normas = {c["norma"]: c for c in r.chequeos}
    assert normas["C.15-4"]["valor"] == pytest.approx(550 + 0.7 * 320)
    assert normas["C.15-5"]["valor"] == pytest.approx(1.2 * 400 + 150 + 320)
    # C.15-6: -1.0 D + E <= 0.9 fy Ast con el pilote menos cargado
    assert r.As_traccion == pytest.approx((320 - 120) * 1000 / (0.9 * 420))
    assert r.longitud_refuerzo == pytest.approx(15)  # se arma en toda la longitud
    assert any("C.21.12.4.4" in a for a in r.avisos)


def test_pilote_que_no_cumple_y_errores():
    pil = Pilote(0.3, 10, fc=21)
    r = disenar_pilote(pil, [{"D": 300.0, "L": 150.0}])  # 450 kN > 0.25 f'c Ag = 371 kN
    assert not r.cumple
    with pytest.raises(ValueError):
        disenar_pilote(Pilote(0.3, 10, material="acero"), [{"D": 100.0, "L": 50.0}])
    with pytest.raises(ValueError):
        disenar_pilote(pil, [{"D": 100.0, "L": 50.0}], disipacion="ALTA")
    with pytest.raises(ValueError):
        disenar_pilote(pil, [])
