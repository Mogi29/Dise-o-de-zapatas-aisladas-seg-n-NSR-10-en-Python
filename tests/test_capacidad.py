import pytest

from geotecnia_nsr10.superficiales.capacidad import ParametrosSuelo, capacidad_portante, factores_capacidad


@pytest.mark.parametrize("phi, Nc, Nq, Ng", [
    # Valores de la tabla de factores de capacidad (Das, Tabla 3.3)
    (0, 5.14, 1.00, 0.00),
    (20, 14.83, 6.40, 5.39),
    (30, 30.14, 18.40, 22.40),
    (35, 46.12, 33.30, 48.03),
])
def test_factores_capacidad_vs_tabla(phi, Nc, Nq, Ng):
    c, q, g = factores_capacidad(phi)
    assert c == pytest.approx(Nc, abs=0.02)
    assert q == pytest.approx(Nq, abs=0.02)
    assert g == pytest.approx(Ng, abs=0.02)


def test_arcilla_no_drenada_zapata_cuadrada():
    # phi = 0, c = 50 kPa, B = L = 2 m, Df = 1 m, gamma = 18
    # Nc = 5.14; Fcs = 1 + 1/5.14 = 1.1946; Fcd = 1 + 0.4*0.5 = 1.2
    # qu = 50*5.14*1.1946*1.2 + 18*1*1 = 386.4 kPa
    r = capacidad_portante(ParametrosSuelo(c=50, phi=0, gamma=18), 2, 2, 1)
    assert r["qu"] == pytest.approx(386.4, abs=0.5)
    assert r["q_adm"] == pytest.approx(386.4 / 3, abs=0.2)


def test_phi_fuera_de_rango():
    with pytest.raises(ValueError):
        factores_capacidad(55)
