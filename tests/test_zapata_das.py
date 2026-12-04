"""Validación de la zapata con ejemplos resueltos de Das, "Principles of Foundation
Engineering":

- Ejemplo 3.3 de la edición SI (capacidad portante con la ecuación general y
  nivel freático).
- Apéndice A de la edición de 2016, secciones A.5 (zapata cuadrada) y A.6
  (zapata rectangular): diseño en concreto reforzado con ACI 318, igual en estos
  chequeos al Título C de la NSR-10.

Diferencias con el libro, documentadas en cada prueba:
- 3.3: Das escribe Fqd = 1 + 1.05/B, pero 2 tan 34° (1 - sen 34°)² Df/B con
  Df = 1.22 m da 1 + 0.32/B (1.05 sale con Df = 4 pies, la edición en inglés).
  Con el factor correcto, Qall = 667.2 kN da B = 1.36 m (Das redondea a 1.3 m).
- A.5: Das calcula el acero mínimo con b·d (47.62 cm²); la NSR-10 (C.7.12.2.1)
  y el propio Das en A.6 usan el área bruta b·h. b0 = 4.65 m en el libro es
  4.646 m redondeado, por eso su phiVc es 3462 kN y no 3459 kN.
"""

import pytest

from geotecnia_nsr10.estructural import concreto
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales, Opciones, disenar_zapata
from geotecnia_nsr10.superficiales.capacidad import capacidad_portante_perfil


def test_das_3_3_capacidad_con_nivel_freatico():
    # phi' = 34°, c' = 0, gamma = 16.5, gamma_sat = 18.55, Df = 1.22 m, NF a D1 = 0.61 m, FS = 3
    # q = 0.61*16.5 + 0.61*(18.55 - 9.81) = 15.40 kPa; Nq = 29.44, Ngamma = 41.06 (Tabla 3.3)
    # Fqs = 1 + tan 34° = 1.67; Fgs = 0.6; Fgd = 1
    perfil = PerfilSuelo([Estrato(10, 16.5, gamma_sat=18.55, phi=34)], nivel_freatico=0.61)
    g = capacidad_portante_perfil(perfil, 1.36, 1.36, 1.22, 3.0)
    assert g["q"] == pytest.approx(15.40, abs=0.01)
    assert g["gamma_eq"] == pytest.approx(18.55 - 9.81)
    assert g["Nq"] == pytest.approx(29.44, abs=0.01)
    assert g["Ngamma"] == pytest.approx(41.06, abs=0.01)
    assert g["Fqs"] == pytest.approx(1.67, abs=0.01)
    assert g["Fgs"] == pytest.approx(0.6)
    # Fqd = 1 + 2 tan 34° (1 - sen 34°)² (1.22 / 1.36) = 1 + 0.2621 * 0.8971 = 1.2351
    assert g["Fqd"] == pytest.approx(1.2351, abs=1e-4)
    # qu = 15.40*29.44*1.67*1.2351 + 0.5*8.74*1.36*41.06*0.6 = 935.2 + 146.4 (con Fqs = 1.6745: 937.7 + 146.4)
    assert g["qu"] == pytest.approx(937.7 + 146.4, rel=1e-3)
    # Qall = qall B² = 667.2 kN se cumple con B = 1.36 m (Das: B ≈ 1.3 m)
    assert g["q_adm"] * 1.36 ** 2 == pytest.approx(667.2, rel=2e-3)


def test_das_a5_zapata_cuadrada():
    # D = 1125, L = 675 kN, columna 0.5 x 0.5, f'c = 20.68, fy = 413.7 MPa, zapata 4 x 4,
    # h = 0.75, d = 0.6615 m; qs = (1.2*1125 + 1.6*675) / 16 = 2430 / 16 = 151.88 kPa
    qs, B, d = 151.88, 4.0, 0.6615
    v = concreto.cortante_una_direccion(qs, B, B, 0.5, d, 20.68)
    assert v["Vu"] == pytest.approx(661.3, abs=0.1)          # Das: 661.3 kN
    assert v["phiVc"] == pytest.approx(1534.2, abs=0.1)      # Das: 1534.2 kN
    p = concreto.punzonamiento(qs, B, B, 0.5, 0.5, d, 20.68)
    assert p["Vu"] == pytest.approx(2225.18, abs=0.1)        # Das: 2225.18 kN
    assert p["b0"] == pytest.approx(4.646)                   # Das: 4.65 m
    assert p["phiVc"] == pytest.approx(3462, rel=1e-3)       # Das: 3462 kN (con b0 = 4.65)
    Mu = concreto.momento_cara(qs, B, B, 0.5)
    assert Mu == pytest.approx(930.27, abs=0.01)             # Das: 930.27 kN·m
    f = concreto.acero_flexion(Mu, B, d, 0.75, 20.68, 413.7)
    assert f["As_req"] == pytest.approx(3800, rel=0.015)     # Das: 0.0038 m² (a = 0.0226 m redondeado)
    assert f["As"] == pytest.approx(0.0018 * 4 * 0.75 * 1e6)  # NSR-10: área bruta (Das: 0.0018 b d)


def test_das_a5_diseno_completo():
    # Das: q_all(net) = 145 - 1.25*21.97 = 117.54 kPa, A = 1800 / 117.54 = 15.31 m² -> usa 4 x 4 m
    # La librería toma el múltiplo de 5 cm: B = 3.95 m (15.60 m²). Das supone h = 0.75 m "más que
    # suficiente"; la librería busca la menor h que cumple (0.60 m, controla el punzonamiento).
    r = disenar_zapata(Cargas(1125, 675), Columna(0.5, 0.5), q_adm=145,
                       materiales=Materiales(fc=20.68, fy=413.7), opciones=Opciones(Df=1.25, gamma_prom=21.97))
    assert r.planta["q_ef"] == pytest.approx(117.54, abs=0.01)
    assert r.B == pytest.approx(3.95) and r.L == pytest.approx(3.95)
    assert r.qu == pytest.approx(2430 / 3.95 ** 2)
    assert r.h <= 0.75 and r.cumple


def test_das_a6_zapata_rectangular():
    # D = 290, L = 110 kN, columna 0.4 x 0.4, zapata 1.5 x 3 m, qs = 524 / 4.5 = 116.44 kPa
    # Con h = 0.45: d = 0.366 m
    qs, d = 116.44, 0.366
    v = concreto.cortante_una_direccion(qs, 3.0, 1.5, 0.4, d, 20.68)
    assert v["Vu"] == pytest.approx(163.13, abs=0.01)        # Das: 163.13 kN
    assert v["phiVc"] == pytest.approx(318.3, abs=0.1)       # Das: 318.3 kN
    p = concreto.punzonamiento(qs, 1.5, 3.0, 0.4, 0.4, d, 20.68)
    assert p["Vu"] == pytest.approx(455.66, abs=0.01)        # Das: 455.66 kN
    assert p["phiVc"] == pytest.approx(1262.25, abs=0.2)     # Das: 1262.25 kN
    # Flexión en la dirección larga con h = 0.48, d = 0.396: Mu = 147.59 kN·m, As = 0.00102 m²
    Ml = concreto.momento_cara(qs, 3.0, 1.5, 0.4)
    assert Ml == pytest.approx(147.59, abs=0.01)
    assert concreto.acero_flexion(Ml, 1.5, 0.396, 0.48, 20.68, 413.7)["As_req"] == pytest.approx(1020, rel=0.01)
    # Dirección corta: Mu = 52.83 kN·m; banda central con 2 / (beta + 1) = 2/3 del acero
    assert concreto.momento_cara(qs, 1.5, 3.0, 0.4) == pytest.approx(52.83, abs=0.01)
    assert concreto.fraccion_banda_central(1.5, 3.0) == pytest.approx(2 / 3)
