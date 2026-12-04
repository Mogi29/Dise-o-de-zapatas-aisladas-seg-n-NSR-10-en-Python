import pytest

from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, ParametrosSuelo, disenar_zapata
from geotecnia_nsr10.superficiales.dimensionamiento import dimensionar_planta, presiones, presiones_suelo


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


def test_contacto_parcial_en_una_direccion():
    # P = 1000, B = L = 2, e = 0.5 > B/6: contacto en 3 (1 - 0.5) = 1.5 m (75 %),
    # q_max = 2 P / (3 L (B/2 - e)) = 2000 / 3 = 666.7 kPa
    assert presiones_suelo(1000, 500, 0, 2, 2) == pytest.approx((2000 / 3, 0.0, 0.75))
    assert presiones_suelo(1000, 0, 500, 2, 2) == pytest.approx((2000 / 3, 0.0, 0.75))
    # dentro del núcleo es la distribución lineal
    assert presiones_suelo(600, 100, 0, 2, 2) == pytest.approx((225, 75, 1.0))
    with pytest.raises(ValueError):
        presiones_suelo(1000, 1000, 0, 2, 2)  # resultante en el borde


def test_contacto_parcial_numerico():
    # Con un momento mínimo en y se usa la solución numérica: debe dar la exacta de una dirección
    qmax, _, contacto = presiones_suelo(1000, 500, 1e-6, 2, 2)
    assert qmax == pytest.approx(2000 / 3, rel=1e-3)
    assert contacto == pytest.approx(0.75, abs=0.01)
    # Contacto triangular en una esquina, con catetos a = b = 1.6 m en una zapata de 2 x 2:
    # el volumen de presiones es una pirámide con la resultante a a/4 y b/4 de la esquina,
    # ex = ey = 1 - 0.4 = 0.6 m, q_max = 6 P / (a b) = 6000 / 2.56 = 2343.75 kPa, área = 0.32 de la base
    qmax, _, contacto = presiones_suelo(1000, 600, 600, 2, 2)
    assert qmax == pytest.approx(2343.75, rel=2e-3)
    assert contacto == pytest.approx(0.32, abs=0.01)


def test_dimensionamiento_con_contacto_parcial():
    # P = 800, Mx = 400 (e = 0.5), q_ef = 300 - 30 = 270 kPa
    # En el núcleo: B >= 6e = 3.0 m (q_max = 800/9 * 2 = 177.8 kPa)
    assert dimensionar_planta(800, Mx=400, q_adm=300)["B"] == pytest.approx(3.0)
    # Con 75 % de contacto: 3 (B/2 - 0.5) >= 0.75 B -> B >= 2.0; q_max = 1600 / (3 B (B/2 - 0.5)) <= 270
    # B = 2.50: 284.4 kPa (no); B = 2.55: 269.9 kPa (sí), contacto = 3 * 0.775 / 2.55 = 0.912
    r = dimensionar_planta(800, Mx=400, q_adm=300, contacto_min=0.75)
    assert r["B"] == pytest.approx(2.55)
    assert r["q_max"] == pytest.approx(1600 / (3 * 2.55 * 0.775))
    assert r["contacto"] == pytest.approx(3 * 0.775 / 2.55)


def test_diseno_con_contacto_parcial():
    r = disenar_zapata(Cargas(PD=500, PL=200, MxD=250, MxL=100), Columna(0.4, 0.4), q_adm=300,
                       opciones=Opciones(contacto_min=0.75))
    assert r.planta["contacto"] < 1
    assert any("núcleo central" in a for a in r.avisos)
    assert "contacto parcial" in r.resumen()
    # la presión última sale sin tracción: mayor que la de la distribución lineal
    Pu, Mux = 1.2 * 500 + 1.6 * 200, 1.2 * 250 + 1.6 * 100
    assert r.qu >= presiones(Pu, Mux, 0, r.B, r.L)[0] - 1e-9


def test_solicitaciones_con_presion_trapezoidal():
    from geotecnia_nsr10.superficiales.diseno import _solicitaciones
    from geotecnia_nsr10.superficiales.dimensionamiento import plano_presiones
    # Pu = 1000, Mux = 200, zapata 2 x 2: q = 250 + 150 x (100 a 400 kPa). Columna 0.4 x 0.4, d = 0.4.
    plano = plano_presiones(1000, 200, 0, 2, 2)
    assert plano == pytest.approx((250, 150, 0))
    s = _solicitaciones([(1000, plano)], 2, 2, 0.4, 0.4, 0.4)
    # punzonamiento: 1000 - 250 * 0.8^2 = 840 kN (el término lineal se anula en la zona simétrica)
    assert s["pz"] == pytest.approx(840)
    # cortante a d de la cara (x = 0.6): 2 * [250 * 0.4 + 75 (1 - 0.36)] = 296 kN
    assert s["vx"] == pytest.approx(296)
    # momento en la cara (x = 0.2), u = x - 0.2: 2 * int_0^0.8 (280 + 150 u) u du = 2 * (89.6 + 25.6) = 230.4
    # (con la presión máxima uniforme daba 400 * 2 * 0.8^2 / 2 = 256)
    assert s["mx"] == pytest.approx(230.4, rel=1e-4)
    # en y la presión media es 250: 500 kN/m de ancho por int_0^0.8 u du = 0.32 -> 160 kN·m
    assert s["my"] == pytest.approx(160, rel=1e-4)


def test_solicitaciones_con_contacto_parcial():
    from geotecnia_nsr10.superficiales.diseno import _solicitaciones
    from geotecnia_nsr10.superficiales.dimensionamiento import plano_presiones
    # Pu = 1000, Mux = 500, zapata 2 x 2: triángulo de 666.7 kPa en x = 1 a 0 en x = -0.5
    plano = plano_presiones(1000, 500, 0, 2, 2)
    a, b, _ = plano
    assert a + b * 1 == pytest.approx(2000 / 3) and a + b * (-0.5) == pytest.approx(0)
    assert plano_presiones(1000, -500, 0, 2, 2)[1] == pytest.approx(-b)  # momento al otro lado
    # momento en la cara x = 0.2: q = 444.44 (u + 0.7), 2 * 444.44 * (0.8^3/3 + 0.7 * 0.8^2/2) = 350.8 kN·m
    s = _solicitaciones([(1000, plano)], 2, 2, 0.4, 0.4, 0.4)
    assert s["mx"] == pytest.approx(2 * 4000 / 9 * (0.8 ** 3 / 3 + 0.35 * 0.64), rel=1e-3)


def test_esfuerzo_punzonamiento_con_momento():
    from geotecnia_nsr10.estructural.concreto import esfuerzo_punzonamiento
    # Columna 0.4 x 0.4, d = 0.4: b1 = b2 = 0.8, b0 = 3.2 m
    # gamma_f = 1 / (1 + 2/3) = 0.6 (Ec. C.13-1) -> gamma_v = 0.4 (Ec. C.11-37)
    # Jc = 0.4*0.8^3/6 + 0.8*0.4^3/6 + 0.4*0.8*0.8^2/2 = 0.145067 m4
    # vu = 840/(3.2*0.4) + 0.4*200*0.4/0.145067 = 656.25 + 220.59 = 876.84 kPa
    e = esfuerzo_punzonamiento(840, 200, 0, 0.4, 0.4, 0.4)
    assert e["gamma_vx"] == pytest.approx(0.4)
    assert e["Jcx"] == pytest.approx(0.145067, abs=1e-6)
    assert e["vu"] == pytest.approx(876.84, abs=0.01)
    # sin momento es el cortante promedio; con momentos en x y en y se suman en la esquina
    assert esfuerzo_punzonamiento(840, 0, 0, 0.4, 0.4, 0.4)["vu"] == pytest.approx(656.25)
    assert esfuerzo_punzonamiento(840, 200, 200, 0.4, 0.4, 0.4)["vu"] == pytest.approx(656.25 + 2 * 220.59,
                                                                                         abs=0.02)


def test_diseno_con_momento_revisa_c11117():
    r = disenar_zapata(Cargas(PD=600, PL=300, MxD=60, MxL=30), Columna(0.4, 0.4), q_adm=250)
    p = r.punzonamiento
    assert p["cumple"] and p["vu"] <= p["phi_vn"]
    assert p["relacion"] == pytest.approx(p["vu"] / p["phi_vn"])
    assert p["vu"] > p["Vu"] / (p["b0"] * r.d)  # el momento aumenta el esfuerzo
    assert "C.11.11.7" in r.resumen()
    # sin momentos no se agrega la revisión
    assert "vu" not in disenar_zapata(Cargas(PD=600, PL=300), Columna(0.4, 0.4), q_adm=250).punzonamiento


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
