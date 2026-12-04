"""Pruebas de las tablestacas en arena (Das, Principles of Foundation Engineering, edición SI, cap. 9).

El libro trabaja con Ka y Kp redondeados (0.307 y 3.25 en el 9.1) y redondea L4 al resolver por tanteo:
- Ejemplo 9.1: escribe L4 ≈ 4.8 m, pero su propia cuártica L4^4 + 7.66 L4^3 - 16.65 L4^2 - 151.93 L4
  - 230.72 = 0 tiene la raíz 4.747 m; con los coeficientes sin redondear la raíz es 4.742 m.
- Ejemplo 9.5: escribe L4 = 2.7 m; su cúbica da 2.682 m. Con ese valor F = 209.07 - 0.5(9.69)(2.667)(2.682²)
  = 116.13 kN/m (el libro da 114.87 ≈ 115) y, con su Ec. 9.69, Mmax = 351.97 kN·m/m (el libro da 344.9).
"""

import pytest

from geotecnia_nsr10.pantallas import Tablestaca, analizar_tablestaca


def test_das_9_1_voladizo_en_arena():
    r = analizar_tablestaca(Tablestaca(2, 3, 15.9, 32, 19.33, sigma_adm=172e3))
    assert r.sigma1 == pytest.approx(9.763, abs=0.02)
    assert r.sigma2 == pytest.approx(18.53, abs=0.03)
    assert r.L3 == pytest.approx(0.66, abs=0.005)
    assert r.P == pytest.approx(58.32, abs=0.1)
    assert r.z_barra == pytest.approx(2.23, abs=0.005)
    assert r.L4 == pytest.approx(4.747, abs=0.01)  # libro: ≈ 4.8 por tanteo
    assert r.D_teorica == pytest.approx(0.66 + 4.747, abs=0.015)
    assert r.longitud == pytest.approx(2 + 3 + 1.3 * r.D_teorica)
    # Mmax = 209.39 kN·m/m y S = 1.217e-3 m3/m (libro)
    assert r.M_max == pytest.approx(209.39, rel=0.003)
    assert r.S_requerido == pytest.approx(1.217e-3, rel=0.003)
    # equilibrio del diagrama completo: la suma de fuerzas horizontales es nula
    d = r.diagrama
    assert abs(sum((z2 - z1) * (p1 + p2) / 2 for (z1, p1), (z2, p2) in zip(d, d[1:]))) < 1e-6 * r.P


def test_das_9_5_anclada_soporte_libre():
    r = analizar_tablestaca(Tablestaca(3.05, 6.1, 16, 30, 19.5, ancla=1.53))
    assert r.sigma1 == pytest.approx(16.27, abs=0.01)
    assert r.sigma2 == pytest.approx(35.97, abs=0.01)
    assert r.L3 == pytest.approx(1.39, abs=0.005)
    assert r.P == pytest.approx(209.07, rel=0.001)
    assert r.z_barra == pytest.approx(4.21, abs=0.005)
    assert r.L4 == pytest.approx(2.682, abs=0.003)  # libro: 2.7
    assert r.F_ancla == pytest.approx(116.13, rel=0.002)  # libro: 114.87 con L4 = 2.7
    assert r.M_max == pytest.approx(351.97, rel=0.003)  # libro: 344.9 con F = 115
    assert r.z_M_max == pytest.approx(3.05 + 4.014, abs=0.02)
    # equilibrio: el área del diagrama neto es igual a la fuerza del ancla
    d = r.diagrama
    area = sum((z2 - z1) * (p1 + p2) / 2 for (z1, p1), (z2, p2) in zip(d, d[1:]))
    assert area == pytest.approx(r.F_ancla, rel=1e-9)


def test_sin_nivel_freatico_y_fs_sobre_kp():
    # sin agua: gamma en todo y L2 = 0; con FS sobre Kp la pantalla es más larga
    seca = analizar_tablestaca(Tablestaca(5, 0, 18, 30, nivel_freatico=False))
    assert seca.sigma2 == pytest.approx(18 * 5 / 3)
    assert seca.L3 == pytest.approx(30 / (18 * (3 - 1 / 3)))
    fs = analizar_tablestaca(Tablestaca(5, 0, 18, 30, nivel_freatico=False, FS_Kp=1.5))
    assert fs.D_teorica > seca.D_teorica


def test_datos_invalidos():
    with pytest.raises(ValueError):
        Tablestaca(2, 3, 18, 30)  # con nivel freático falta gamma_sat
    with pytest.raises(ValueError):
        Tablestaca(2, 3, 18, 30, nivel_freatico=False)  # sin agua, L2 debe ser 0
    with pytest.raises(ValueError):
        Tablestaca(2, 3, 18, 30, 20, ancla=3)  # ancla bajo el nivel freático
    with pytest.raises(ValueError):
        analizar_tablestaca(Tablestaca(2, 3, 18, 10, 20, FS_Kp=3.0))  # Kp/FS < Ka
