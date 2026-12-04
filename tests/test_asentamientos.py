"""Pruebas de incremento de esfuerzo y asentamientos.

Valores calculados a mano con las expresiones de cada módulo.
"""

import pytest

from geotecnia_nsr10.asentamientos import (
    asentamiento_capa, asentamiento_consolidacion, asentamiento_en_el_tiempo, asentamiento_schmertmann, factor_esquina,
    factor_tiempo, grado_consolidacion, incremento_2a1, incremento_boussinesq,
    tiempo_consolidacion,
)
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo


# ---------------------------------------------------------------- esfuerzos

@pytest.mark.parametrize("m, n, I", [
    (1.0, 1.0, 0.1752),   # tabla de factores de influencia bajo la esquina (Newmark)
    (2.0, 1.0, 0.1999),
    (0.5, 0.5, 0.0840),
    (1e6, 1e6, 0.25),     # rectángulo infinito: un cuarto del semiespacio
])
def test_factor_esquina(m, n, I):
    assert factor_esquina(m, n, 1.0) == pytest.approx(I, abs=1e-4)


def test_incremento_por_superposicion():
    # Bajo el centro de 2 x 2 a z = 1: 4 rectángulos de 1 x 1 -> 4 * 0.1752 = 0.7008
    assert incremento_boussinesq(100, 2, 2, 1.0) == pytest.approx(70.08, abs=0.01)
    # Bajo la esquina de 2 x 2 a z = 1: un rectángulo con m = n = 2 -> 0.2325
    assert incremento_boussinesq(100, 2, 2, 1.0, x=1, y=1) == pytest.approx(23.25, abs=0.01)
    # Fuera de la zapata el aporte es pequeño pero positivo
    assert 0 < incremento_boussinesq(100, 2, 2, 1.0, x=5) < 1
    # En la superficie, q bajo la zapata y 0 fuera
    assert incremento_boussinesq(100, 2, 2, 0.0) == 100
    assert incremento_boussinesq(100, 2, 2, 0.0, x=3) == 0


def test_metodo_2a1():
    # q * B * L / ((B + z)(L + z)) = 100 * 4 / 9 = 44.44
    assert incremento_2a1(100, 2, 2, 1.0) == pytest.approx(44.44, abs=0.01)


# ---------------------------------------------------------------- Schmertmann

def test_schmertmann_estrato_uniforme():
    # B = L = 2 m, Df = 1 m, gamma = 18 sin NF, E = 20000 kPa, q = 200 kPa
    # dq = 200 - 18 = 182; C1 = 1 - 0.5*18/182 = 0.9505
    # sigma'_vp a Df + B/2 = 2 m: 36 kPa; Izp = 0.5 + 0.1 sqrt(182/36) = 0.7248
    # área del diagrama Iz = 1*(0.1 + 0.7248)/2 + 3*0.7248/2 = 1.4997 m
    # Se = 0.9505 * 182 * 1.4997 / 20000 = 0.01297 m
    p = PerfilSuelo([Estrato(10, 18, E=20000)])
    r = asentamiento_schmertmann(p, 2, 2, 1, 200)
    assert r["C1"] == pytest.approx(0.9505, abs=1e-4)
    assert r["Izp"] == pytest.approx(0.7248, abs=1e-4)
    assert r["Se"] == pytest.approx(0.012972, abs=1e-6)
    assert r["z_influencia"] == pytest.approx(5.0)


def test_schmertmann_dos_estratos():
    # Mismo caso con E = 10000 hasta 3 m y E = 30000 debajo.
    # Integral por tramos (z bajo la base): 0-1 m y 1-2 m con E = 10000; 2-4 m con E = 30000
    #   Iz(2) = 0.7248 * (4 - 2)/3 = 0.4832
    #   suma = (0.1 + 0.7248)/2/10000 + (0.7248 + 0.4832)/2/10000 + 0.4832/2*2/30000
    # Se = 0.9505 * 182 * suma = 0.02037 m
    p = PerfilSuelo([Estrato(3, 18, E=10000), Estrato(7, 18, E=30000)])
    assert asentamiento_schmertmann(p, 2, 2, 1, 200)["Se"] == pytest.approx(0.020371, abs=1e-6)


def test_schmertmann_corrida_y_fluencia():
    p = PerfilSuelo([Estrato(20, 18, E=20000)])
    r = asentamiento_schmertmann(p, 1.5, 15, 1, 150, t_anios=10)
    # L/B = 10: diagrama de zapata corrida, influencia hasta 4B = 6 m bajo la base
    assert r["z_influencia"] == pytest.approx(7.0)
    # C2 = 1 + 0.2 log10(10 / 0.1) = 1.4
    assert r["C2"] == pytest.approx(1.4)


def test_schmertmann_sin_carga_neta_y_errores():
    p = PerfilSuelo([Estrato(10, 18, E=20000)])
    assert asentamiento_schmertmann(p, 2, 2, 1, 10)["Se"] == 0.0
    with pytest.raises(ValueError, match="módulo E"):
        asentamiento_schmertmann(PerfilSuelo([Estrato(10, 18)]), 2, 2, 1, 200)
    with pytest.raises(ValueError, match="perfil"):
        asentamiento_schmertmann(PerfilSuelo([Estrato(4, 18, E=1e4)]), 2, 2, 1, 200)


# ---------------------------------------------------------------- consolidación

def test_asentamiento_capa_tres_casos():
    # H = 4 m, Cc = 0.3, Cr = 0.05, e0 = 0.9, sigma'_0 = 60, delta = 40 -> sigma'_f = 100
    # NC: 0.3*4/1.9 * log10(100/60) = 0.14011 m
    assert asentamiento_capa(4, 0.3, 0.9, 60, 40) == pytest.approx(0.14011, abs=1e-5)
    # OC sin pasar sigma'_p = 120: 0.05*4/1.9 * log10(100/60) = 0.02335 m
    assert asentamiento_capa(4, 0.3, 0.9, 60, 40, Cr=0.05, sigma_p=120) == pytest.approx(0.02335, abs=1e-5)
    # OC pasando sigma'_p = 80: 0.05*4/1.9*log10(80/60) + 0.3*4/1.9*log10(100/80) = 0.07436 m
    assert asentamiento_capa(4, 0.3, 0.9, 60, 40, Cr=0.05, sigma_p=80) == pytest.approx(0.07436, abs=1e-5)
    assert asentamiento_capa(4, 0.3, 0.9, 60, 0) == 0.0
    with pytest.raises(ValueError):
        asentamiento_capa(4, 0.3, 0.9, 60, 40, sigma_p=80)  # OC sin Cr


@pytest.fixture
def perfil_arcilla():
    """Arena 2 m sobre arcilla NC de 4 m (Cc = 0.3, e0 = 0.9) sobre roca; NF a 2 m."""
    return PerfilSuelo(
        [Estrato(2, 18, phi=30, nombre="Arena"),
         Estrato(4, 17, gamma_sat=18, c=20, Cc=0.3, e0=0.9, nombre="Arcilla"),
         Estrato(4, 20, E=50000, nombre="Roca")],
        nivel_freatico=2,
    )


def test_consolidacion_bajo_zapata_una_subcapa(perfil_arcilla):
    # Zapata 2 x 2, Df = 1, q = 150 -> dq = 150 - 18 = 132 kPa
    # Centro de la arcilla: z = 4 m; sigma'_0 = 36 + 2*(18 - 9.81) = 52.38 kPa
    # z bajo la base = 3 m: I = 4 * factor_esquina(1, 1, 3) = 0.17894; delta = 132*0.17894 = 23.62
    # S = 0.3*4/1.9 * log10((52.38 + 23.62)/52.38) = 0.10209 m
    assert 4 * factor_esquina(1, 1, 3) == pytest.approx(0.17894, abs=1e-5)
    r = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150, espesor_subcapa=4)
    assert len(r["filas"]) == 1
    assert r["filas"][0]["sigma0"] == pytest.approx(52.38)
    assert r["Sc"] == pytest.approx(0.10209, abs=1e-5)


def test_consolidacion_subcapas_y_ocr(perfil_arcilla):
    r = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150)
    assert len(r["filas"]) == 8  # 4 m en subcapas de 0.5 m
    # con subcapas el esfuerzo bajo la zapata se distribuye mejor: mayor asentamiento
    assert r["Sc"] > 0.10209
    # una arcilla sobreconsolidada (OCR = 3, Cr = 0.05) asienta mucho menos
    oc = PerfilSuelo(
        [Estrato(2, 18, phi=30), Estrato(4, 17, gamma_sat=18, Cc=0.3, Cr=0.05, e0=0.9, ocr=3),
         Estrato(4, 20)], nivel_freatico=2)
    assert asentamiento_consolidacion(oc, 2, 2, 1, 150)["Sc"] < r["Sc"] / 3



def test_zona_de_influencia(perfil_arcilla):
    # Subcapa de 2 a 6 m (centro z = 4 m): delta = 23.62 < 0.5 * 52.38 = 26.19 -> no cuenta
    r = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150, espesor_subcapa=4, limite_influencia=0.5)
    assert r["Sc"] == 0 and r["z_influencia"] == pytest.approx(2.0) and not r["filas"][0]["influye"]
    # con f = 0.4 (23.62 > 20.95) cuenta completa
    r = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150, espesor_subcapa=4, limite_influencia=0.4)
    assert r["Sc"] == pytest.approx(0.10209, abs=1e-5) and r["z_influencia"] is None
    # en subcapas: solo cuentan las de arriba del primer delta < f sigma'_0, y el total baja
    todo = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150)
    r = asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150, limite_influencia=0.5)
    dentro = [x for x in todo["filas"] if x["dsigma"] >= 0.5 * x["sigma0"]]
    assert r["Sc"] == pytest.approx(sum(x["S"] for x in dentro)) and r["Sc"] < todo["Sc"]
    with pytest.raises(ValueError):
        asentamiento_consolidacion(perfil_arcilla, 2, 2, 1, 150, limite_influencia=1.5)


# ---------------------------------------------------------------- tiempo

def test_factor_tiempo_y_grado():
    # Valores clásicos: U = 50 % -> Tv = 0.197; U = 90 % -> Tv = 0.848
    assert factor_tiempo(0.5) == pytest.approx(0.197, abs=1e-3)
    assert factor_tiempo(0.9) == pytest.approx(0.848, abs=1e-3)
    assert grado_consolidacion(0.197) == pytest.approx(0.50, abs=1e-3)
    assert grado_consolidacion(0.848) == pytest.approx(0.90, abs=1e-3)
    assert grado_consolidacion(0) == 0.0


def test_tiempo_consolidacion():
    # U = 90 %, Hdr = 2 m, cv = 1.5 m2/año: t = 0.848 * 4 / 1.5 = 2.26 años
    assert tiempo_consolidacion(0.9, 2, 1.5) == pytest.approx(2.261, abs=1e-3)
    with pytest.raises(ValueError):
        factor_tiempo(1.0)


# ---------------------------------------------------------------- en el diseño

def _perfil_completo():
    return PerfilSuelo(
        [Estrato(2, 18, phi=30, E=25000, nombre="Arena"),
         Estrato(4, 17, gamma_sat=18, Cc=0.3, e0=0.9, E=4000, nombre="Arcilla"),
         Estrato(6, 20, E=80000, nombre="Grava")],
        nivel_freatico=2,
    )


def test_asentamientos_en_el_diseno():
    from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata
    perfil = _perfil_completo()
    r = disenar_zapata(Cargas(600, 300), Columna(0.4, 0.4), perfil=perfil,
                       opciones=Opciones(Df=1.0))
    a = r.asentamientos
    # presión de servicio: P/(B L) + gamma_prom * Df
    assert a["q"] == pytest.approx(900 / (r.B * r.L) + 20 * 1.0)
    assert a["Se"] == pytest.approx(asentamiento_schmertmann(perfil, r.B, r.L, 1.0, a["q"])["Se"])
    assert a["Sc"] == pytest.approx(asentamiento_consolidacion(perfil, r.B, r.L, 1.0, a["q"])["Sc"])
    assert a["total"] == pytest.approx(a["Se"] + a["Sc"])
    assert a["cumple"] is None and r.cumple  # sin máximo no se verifica
    assert "Asentamientos" in r.resumen()


@pytest.mark.parametrize("maximo, cumple", [(0.05, False), (1.0, True)])
def test_asentamiento_maximo(maximo, cumple):
    from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata
    r = disenar_zapata(Cargas(600, 300), Columna(0.4, 0.4), perfil=_perfil_completo(),
                       opciones=Opciones(Df=1.0, asentamiento_max=maximo))
    assert r.asentamientos["cumple"] is cumple
    assert r.cumple is cumple


def test_perfil_sin_parametros_de_deformacion():
    from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata
    perfil = PerfilSuelo([Estrato(10, 18, gamma_sat=20, phi=30)], nivel_freatico=2)
    r = disenar_zapata(Cargas(600, 300), Columna(0.4, 0.4), perfil=perfil,
                       opciones=Opciones(Df=1.0))
    assert r.asentamientos is None
    assert any("no calculado" in a for a in r.avisos)


def test_estrato_compresible_necesita_e0():
    with pytest.raises(ValueError):
        Estrato(4, 18, Cc=0.3)
    with pytest.raises(ValueError):
        Estrato(4, 18, ocr=0.5)


def test_asentamiento_en_el_tiempo():
    # Arcilla de 4 m bajo la base, drenaje doble: Hdr = 2 m. Con cv = 1.5 m2/año,
    # t = 0.197 * 4 / 1.5 = 0.5253 años da Tv = 0.197 y U = 50 %: S = Sc / 2.
    # Con drenaje simple Hdr = 4 m: Tv = 0.197 / 4 = 0.04925, U = sqrt(4 Tv / pi) = 25.04 %.
    perfil = PerfilSuelo(
        [Estrato(2, 18, phi=30), Estrato(4, 17, gamma_sat=18, Cc=0.3, e0=0.9, cv=1.5, nombre="Arcilla"),
         Estrato(4, 20)], nivel_freatico=2)
    cons = asentamiento_consolidacion(perfil, 2, 2, 1, 150)
    t = 0.197 * 4 / 1.5
    r = asentamiento_en_el_tiempo(perfil, cons, 1, t)
    assert r["estratos"][0]["Hdr"] == pytest.approx(2.0)
    assert r["estratos"][0]["Sc"] == pytest.approx(cons["Sc"])
    assert r["S"] == pytest.approx(cons["Sc"] / 2, rel=2e-3)
    simple = asentamiento_en_el_tiempo(perfil, cons, 1, t, drenaje_doble=False)
    assert simple["estratos"][0]["U"] == pytest.approx(0.2504, abs=1e-3)
    assert asentamiento_en_el_tiempo(perfil, cons, 1, 0)["S"] == 0.0
    sin_cv = PerfilSuelo([Estrato(2, 18), Estrato(4, 17, Cc=0.3, e0=0.9), Estrato(4, 20)])
    with pytest.raises(ValueError):
        asentamiento_en_el_tiempo(sin_cv, asentamiento_consolidacion(sin_cv, 2, 2, 1, 150), 1, 1)
