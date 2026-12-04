"""Pruebas del perfil de suelo y los esfuerzos in situ.

Todos los valores esperados se calcularon a mano con gamma_w = 9.81 kN/m3.
"""

import pytest

from geotecnia_nsr10.suelo import Estrato, PerfilSuelo


@pytest.fixture
def perfil_tres_estratos():
    """Arena seca de 3 m sobre arena saturada de 4 m sobre arcilla de 5 m,
    con el nivel freático en el contacto entre las dos arenas (z = 3 m)."""
    return PerfilSuelo(
        estratos=[
            Estrato(espesor=3.0, gamma=16.5, nombre="Arena seca"),
            Estrato(espesor=4.0, gamma=17.5, gamma_sat=19.25, nombre="Arena saturada"),
            Estrato(espesor=5.0, gamma=17.0, gamma_sat=18.0, c=25, nombre="Arcilla"),
        ],
        nivel_freatico=3.0,
    )


@pytest.mark.parametrize(
    "z, sigma, u, sigma_ef",
    [
        # Cálculo manual:
        # z = 3:  sigma = 3*16.5 = 49.5; u = 0
        # z = 5:  sigma = 49.5 + 2*19.25 = 88.0;  u = 2*9.81 = 19.62
        # z = 7:  sigma = 49.5 + 4*19.25 = 126.5; u = 4*9.81 = 39.24
        # z = 12: sigma = 126.5 + 5*18.0 = 216.5; u = 9*9.81 = 88.29
        (0.0, 0.0, 0.0, 0.0),
        (3.0, 49.5, 0.0, 49.5),
        (5.0, 88.0, 19.62, 68.38),
        (7.0, 126.5, 39.24, 87.26),
        (12.0, 216.5, 88.29, 128.21),
    ],
)
def test_esfuerzos_tres_estratos(perfil_tres_estratos, z, sigma, u, sigma_ef):
    p = perfil_tres_estratos
    assert p.esfuerzo_total(z) == pytest.approx(sigma, abs=0.01)
    assert p.presion_poros(z) == pytest.approx(u, abs=0.01)
    assert p.esfuerzo_efectivo(z) == pytest.approx(sigma_ef, abs=0.01)


def test_nivel_freatico_dentro_de_un_estrato():
    # Un estrato de 10 m (gamma = 17, gamma_sat = 20) con NF a 2 m.
    # z = 5: sigma = 2*17 + 3*20 = 94.0; u = 3*9.81 = 29.43; sigma' = 64.57
    p = PerfilSuelo([Estrato(10.0, gamma=17.0, gamma_sat=20.0)], nivel_freatico=2.0)
    assert p.esfuerzo_total(5.0) == pytest.approx(94.0)
    assert p.presion_poros(5.0) == pytest.approx(29.43)
    assert p.esfuerzo_efectivo(5.0) == pytest.approx(64.57)


def test_nivel_freatico_profundo():
    p = PerfilSuelo([Estrato(5.0, gamma=18.0, gamma_sat=20.0)])
    assert p.esfuerzo_total(3.0) == pytest.approx(54.0)
    assert p.presion_poros(3.0) == 0.0
    assert p.esfuerzo_efectivo(3.0) == pytest.approx(54.0)


def test_sin_gamma_sat_usa_gamma_bajo_el_nivel_freatico():
    # z = 4: sigma = 4*18 = 72; u = 3*9.81 = 29.43
    p = PerfilSuelo([Estrato(6.0, gamma=18.0)], nivel_freatico=1.0)
    assert p.esfuerzo_total(4.0) == pytest.approx(72.0)
    assert p.esfuerzo_efectivo(4.0) == pytest.approx(72.0 - 29.43)


def test_estrato_en_fronteras(perfil_tres_estratos):
    p = perfil_tres_estratos
    assert p.estrato_en(0.0).nombre == "Arena seca"
    assert p.estrato_en(2.99).nombre == "Arena seca"
    assert p.estrato_en(3.0).nombre == "Arena saturada"  # en la frontera, el de abajo
    assert p.estrato_en(12.0).nombre == "Arcilla"        # fondo del perfil
    assert p.profundidad_total == pytest.approx(12.0)


def test_profundidades_clave_incluyen_nivel_freatico():
    p = PerfilSuelo([Estrato(10.0, gamma=17.0, gamma_sat=20.0)], nivel_freatico=2.0)
    assert p.profundidades_clave() == [0.0, 2.0, 10.0]
    tabla = p.tabla_esfuerzos()
    assert [f["z"] for f in tabla] == [0.0, 2.0, 10.0]
    assert tabla[-1]["sigma_ef"] == pytest.approx(34.0 + 8 * 20.0 - 8 * 9.81)


def test_resumen_contiene_tabla(perfil_tres_estratos):
    texto = perfil_tres_estratos.resumen()
    assert "PERFIL DE SUELO" in texto
    assert "Arcilla" in texto
    assert "128.2" in texto


@pytest.mark.parametrize("z", [-0.1, 12.5])
def test_profundidad_fuera_del_perfil(perfil_tres_estratos, z):
    with pytest.raises(ValueError):
        perfil_tres_estratos.esfuerzo_total(z)


def test_datos_invalidos():
    with pytest.raises(ValueError):
        Estrato(espesor=0, gamma=18)
    with pytest.raises(ValueError):
        PerfilSuelo([])
    with pytest.raises(ValueError):
        PerfilSuelo([Estrato(5, 18)], nivel_freatico=-1)


def test_validacion_de_parametros_del_estrato():
    with pytest.raises(ValueError, match="phi"):
        Estrato(2, 18, phi=60)
    with pytest.raises(ValueError, match="phi"):
        Estrato(2, 18, phi=-5)
    with pytest.raises(ValueError, match="cohesión"):
        Estrato(2, 18, c=-5)
    with pytest.raises(ValueError, match="Cr"):
        Estrato(4, 17, Cc=0.3, e0=0.9, ocr=2)
    Estrato(4, 17, Cc=0.3, Cr=0.05, e0=0.9, ocr=2)  # con Cr es válido


def test_peso_saturado_menor_que_el_agua():
    # bajo el NF, gamma_sat < gamma_w haría negativo el esfuerzo efectivo
    with pytest.raises(ValueError, match="peso saturado"):
        PerfilSuelo([Estrato(20, 16, gamma_sat=9)], nivel_freatico=0)
    PerfilSuelo([Estrato(2, 9), Estrato(5, 18, gamma_sat=20)], nivel_freatico=2)  # sobre el NF sí vale
