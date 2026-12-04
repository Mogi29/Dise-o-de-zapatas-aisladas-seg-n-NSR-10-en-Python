import pytest

from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, ParametrosSuelo, disenar_zapata
from geotecnia_nsr10.superficiales.dimensionamiento import dimensionar_planta, presiones


def test_dimensionamiento_carga_centrada():
    # q_ef = 250 - 20*1.5 = 220 kPa ; A = 1000/220 = 4.545 m2 ; B = 2.132 -> 2.15 m
    r = dimensionar_planta(1000, q_adm=250, gamma_prom=20, Df=1.5)
    assert r["B"] == pytest.approx(2.15)
    assert r["L"] == pytest.approx(2.15)
    assert r["q_max"] <= r["q_ef"]


def test_dimensionamiento_con_momento_queda_en_nucleo():
    r = dimensionar_planta(800, Mx=200, q_adm=200)
    assert r["q_min"] >= 0
    assert 200 / 800 <= r["B"] / 6 + 1e-9


def test_presiones_trapezoidales():
    qmax, qmin = presiones(600, 100, 0, 2, 2)
    assert qmax == pytest.approx(150 * (1 + 6 * (1 / 6) / 2))
    assert qmin == pytest.approx(150 * (1 - 0.5))


def test_diseno_completo_cumple():
    r = disenar_zapata(Cargas(PD=600, PL=300), Columna(0.4, 0.4), q_adm=250)
    assert r.cumple
    assert r.d >= 0.15
    assert r.refuerzo_x["As_prov"] >= r.flexion_x["As"]
    assert r.refuerzo_y["As_prov"] >= r.flexion_y["As"]
    # Con 5 cm menos de altura algún chequeo debe fallar (h es la mínima)
    from geotecnia_nsr10.estructural import concreto
    from geotecnia_nsr10.estructural.barras import BARRAS
    h = r.h - 0.05
    d = concreto.peralte_efectivo(h, 0.075, BARRAS[r.refuerzo_x["barra"]][0])
    pz = concreto.punzonamiento(r.qu, r.B, r.L, 0.4, 0.4, d, 21)
    vx = concreto.cortante_una_direccion(r.qu, r.B, r.L, 0.4, d, 21)
    assert not (pz["cumple"] and vx["cumple"])


def test_diseno_rectangular_con_suelo():
    r = disenar_zapata(
        Cargas(PD=500, PL=250, MxD=40, MxL=20),
        Columna(0.5, 0.3),
        suelo=ParametrosSuelo(c=10, phi=28, gamma=18),
        opciones=Opciones(relacion_LB=1.3),
    )
    assert r.cumple
    assert r.L > r.B
    assert r.banda is not None
    assert r.planta["q_max"] <= r.planta["q_ef"]


def test_requiere_una_fuente_de_q_adm():
    with pytest.raises(ValueError):
        disenar_zapata(Cargas(PD=100, PL=50), Columna(0.3, 0.3))


def test_agranda_la_zapata_hasta_anclar_el_refuerzo():
    # Columna de 0.3 x 0.8 y L/B = 0.5: con L = 1.45 m quedan (1.45 - 0.8)/2 - 0.075 = 0.25 m
    # para anclar las #4 y ldh = 0.279 m (C.12.5.2). El lado L debe crecer hasta que quepa el gancho.
    r = disenar_zapata(Cargas(PD=600, PL=300), Columna(0.3, 0.8), q_adm=250,
                       opciones=Opciones(relacion_LB=0.5))
    assert r.cumple
    assert all(f["anclaje"]["cumple"] for f in r.despiece)
    assert r.L >= 0.8 + 2 * (0.075 + 0.279)
    assert r.planta["L"] == r.L
    assert any("agrandó" in a for a in r.avisos)
