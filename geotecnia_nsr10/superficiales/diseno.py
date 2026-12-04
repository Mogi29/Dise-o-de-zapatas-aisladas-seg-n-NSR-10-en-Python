"""Diseño completo de una zapata aislada rectangular bajo columna rectangular.

Flujo:
1. Dimensiones en planta con cargas de servicio (D + L).
2. Presión última de diseño con las combinaciones 1.4D y 1.2D + 1.6L (NSR-10 B.2.4).
3. Altura h mínima (múltiplos de 5 cm) que cumple punzonamiento, cortante
   en una dirección y flexión controlada por tracción.
4. Refuerzo en ambas direcciones, con distribución en banda para zapatas
   rectangulares.
5. Con un perfil de suelo: asentamiento inmediato (si los estratos tienen E)
   y por consolidación (si hay estratos con Cc), con la presión de servicio
   q = P/(B L) + gamma_prom Df, y verificación contra opciones.asentamiento_max.

Simplificación conservadora: cuando hay momentos, el diseño estructural usa
la presión última máxima como si fuera uniforme en toda la zapata.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..asentamientos import asentamiento_consolidacion, asentamiento_schmertmann
from ..estructural import barras, concreto, despiece
from ..suelo import PerfilSuelo
from .capacidad import ParametrosSuelo, capacidad_portante, capacidad_portante_perfil
from .dimensionamiento import dimensionar_planta, plano_presiones, presiones_suelo


@dataclass
class Cargas:
    """Cargas de la columna en kN y kN·m (muerta D y viva L)."""

    PD: float
    PL: float
    MxD: float = 0.0
    MxL: float = 0.0
    MyD: float = 0.0
    MyL: float = 0.0

    def servicio(self):
        return self.PD + self.PL, self.MxD + self.MxL, self.MyD + self.MyL

    def combinaciones_ultimas(self):
        return {
            "1.4D": (1.4 * self.PD, 1.4 * self.MxD, 1.4 * self.MyD),
            "1.2D+1.6L": (1.2 * self.PD + 1.6 * self.PL,
                          1.2 * self.MxD + 1.6 * self.MxL,
                          1.2 * self.MyD + 1.6 * self.MyL),
        }


@dataclass
class Columna:
    c1: float  # dimensión en x [m]
    c2: float  # dimensión en y [m]


@dataclass(frozen=True)  # se usa como valor por defecto de disenar_zapata
class Materiales:
    fc: float = 21.0  # MPa
    fy: float = 420.0  # MPa
    lam: float = 1.0  # concreto de peso normal


@dataclass(frozen=True)  # se usa como valor por defecto de disenar_zapata
class Opciones:
    Df: float = 1.5  # profundidad de desplante [m]
    gamma_prom: float = 20.0  # peso promedio zapata + relleno [kN/m3]
    recubrimiento: float = 0.075  # concreto contra el suelo, C.7.7.1
    relacion_LB: float = 1.0  # L / B deseada
    h_inicial: float = 0.30
    barra_supuesta: str = "#5"
    asentamiento_max: Optional[float] = None  # [m]; si se da, se verifica con el perfil
    # fracción mínima del área en contacto con cargas de servicio; None exige la
    # resultante en el núcleo (q_min >= 0). Es un criterio del diseñador.
    contacto_min: Optional[float] = None


@dataclass
class ResultadoZapata:
    B: float
    L: float
    h: float
    d: float
    planta: dict
    combinacion: str
    qu: float
    punzonamiento: dict
    cortante_x: dict
    cortante_y: dict
    flexion_x: dict
    flexion_y: dict
    refuerzo_x: dict
    refuerzo_y: dict
    banda: Optional[dict] = None
    geotecnia: Optional[dict] = None
    despiece: list = field(default_factory=list)
    cantidades: Optional[dict] = None
    avisos: list = field(default_factory=list)
    asentamientos: Optional[dict] = None

    @property
    def cumple(self) -> bool:
        chequeos = [self.punzonamiento, self.cortante_x, self.cortante_y,
                    self.flexion_x, self.flexion_y] + [f["anclaje"] for f in self.despiece]
        if self.asentamientos and self.asentamientos["cumple"] is not None:
            chequeos.append(self.asentamientos)
        return all(c["cumple"] for c in chequeos)

    def tabla_despiece(self) -> str:
        """Cartilla de hierros en texto."""
        return despiece.tabla_despiece(self.despiece, self.cantidades)

    def resumen(self) -> str:
        def ref(r):
            return f"{r['n']} barras {r['barra']} cada {r['s']*100:.0f} cm (As = {r['As_prov']:.0f} mm2)"

        p = self.punzonamiento
        lineas = [
            "ZAPATA AISLADA - NSR-10",
            f"Dimensiones: B = {self.B:.2f} m, L = {self.L:.2f} m, h = {self.h:.2f} m (d = {self.d:.3f} m)",
        ]
        if self.geotecnia:
            g = self.geotecnia
            lineas.append(
                f"Capacidad portante: q = {g['q']:.1f} kPa, gamma_eq = {g['gamma_eq']:.2f} kN/m3, "
                f"q_ult = {g['qu']:.1f} kPa, q_adm = {g['q_adm']:.1f} kPa (FS = {g['FS']:g})"
            )
            if "caso_nf" in g:
                lineas.append(f"Nivel freático: {g['caso_nf']}")
        if self.asentamientos:
            a = self.asentamientos
            partes = [f"{nombre} = {a[k]*1000:.1f} mm" for k, nombre in
                      (("Se", "inmediato"), ("Sc", "consolidación")) if a[k] is not None]
            limite = (f" <= {a['maximo']*1000:.0f} mm" if a["cumple"] else f" > {a['maximo']*1000:.0f} mm") \
                if a["cumple"] is not None else ""
            lineas.append(f"Asentamientos (q = {a['q']:.1f} kPa): " + ", ".join(partes)
                          + f"; total = {a['total']*1000:.1f} mm{limite}")
        lineas += [
            f"Servicio: q_max = {self.planta['q_max']:.1f} kPa <= q_ef = {self.planta['q_ef']:.1f} kPa; "
            f"q_min = {self.planta['q_min']:.1f} kPa"
            + (f"; contacto parcial en el {100 * self.planta['contacto']:.0f} % del área"
               if self.planta.get("contacto", 1.0) < 1 else ""),
            f"Presión última ({self.combinacion}): qu = {self.qu:.1f} kPa",
            f"Punzonamiento: Vu = {p['Vu']:.1f} kN, phiVc = {p['phiVc']:.1f} kN ({p['relacion']:.2f})"
            + (f"; con transferencia de momento (C.11.11.7): vu = {p['vu']:.0f} kPa <= phi vn = "
               f"{p['phi_vn']:.0f} kPa (gamma_v = {p['gamma_vx']:.2f} / {p['gamma_vy']:.2f})" if "vu" in p else ""),
            f"Cortante x: Vu = {self.cortante_x['Vu']:.1f} kN, phiVc = {self.cortante_x['phiVc']:.1f} kN",
            f"Cortante y: Vu = {self.cortante_y['Vu']:.1f} kN, phiVc = {self.cortante_y['phiVc']:.1f} kN",
            f"Flexión x: Mu = {self.flexion_x['Mu']:.1f} kN·m, As = {self.flexion_x['As']:.0f} mm2",
            f"Flexión y: Mu = {self.flexion_y['Mu']:.1f} kN·m, As = {self.flexion_y['As']:.0f} mm2",
            f"Refuerzo paralelo a B (x): {ref(self.refuerzo_x)}",
            f"Refuerzo paralelo a L (y): {ref(self.refuerzo_y)}",
        ]
        if self.banda:
            b = self.banda
            lineas.append(
                f"Barras de la luz corta (reemplaza la distribución uniforme): "
                f"{b['fraccion']*100:.0f}% del acero en la banda central de "
                f"{b['ancho_banda']:.2f} m -> {ref(b['refuerzo_banda'])}; "
                f"en cada franja exterior: {ref(b['refuerzo_exterior'])}"
            )
        for f in self.despiece:
            a = f["anclaje"]
            lineas.append(f"Anclaje {f['marca']} ({f['barra']}): disponible {a['disponible']:.2f} m, "
                          f"ld = {a['ld']:.2f} m, ldh = {a['ldh']:.2f} m -> {a['tipo']}")
        if self.despiece:
            lineas += ["", "DESPIECE", self.tabla_despiece(), ""]
        lineas.append("CUMPLE" if self.cumple else "NO CUMPLE")
        lineas += [f"Aviso: {a}" for a in self.avisos]
        return "\n".join(lineas)


def _presion_ultima(cargas: Cargas, B: float, L: float):
    mejor = None
    for nombre, (Pu, Mux, Muy) in cargas.combinaciones_ultimas().items():
        qmax, _, _ = presiones_suelo(Pu, Mux, Muy, B, L)  # sin tracción si la resultante sale del núcleo
        if mejor is None or qmax > mejor[1]:
            mejor = (nombre, qmax)
    return mejor


def _planos_ultimos(cargas: Cargas, B: float, L: float) -> list[tuple]:
    """(Pu, Mux, Muy, plano de presiones) de cada combinación mayorada, sin tracción en el suelo."""
    return [(Pu, Mux, Muy, plano_presiones(Pu, Mux, Muy, B, L))
            for Pu, Mux, Muy in cargas.combinaciones_ultimas().values()]


def _integrar(plano, x1, x2, y1, y2, brazo=None, n=40) -> float:
    """Integral de q = max(0, a + b x + c y) (por el brazo, si se da) sobre el
    rectángulo [x1, x2] x [y1, y2], con el punto medio en n x n celdas (exacta
    donde todo el rectángulo está comprimido)."""
    if x2 <= x1 or y2 <= y1:
        return 0.0
    a, b, c = plano
    dx, dy = (x2 - x1) / n, (y2 - y1) / n
    total = 0.0
    for i in range(n):
        x = x1 + (i + 0.5) * dx
        for j in range(n):
            y = y1 + (j + 0.5) * dy
            q = a + b * x + c * y
            if q > 0:
                total += q * (brazo(x, y) if brazo else 1.0)
    return total * dx * dy


def _solicitaciones(planos, B, L, c1, c2, d) -> dict:
    """Vu y Mu de cada chequeo con la distribución real de presiones (la mayor
    de las combinaciones y de los dos lados de la columna)."""
    b1, b2 = c1 + d, c2 + d
    xs, ys = c1 / 2 + d, c2 / 2 + d  # secciones de cortante a d de la cara
    s = {"pz": 0.0, "vx": 0.0, "vy": 0.0, "mx": 0.0, "my": 0.0}
    for Pu, *_, p in planos:
        s["pz"] = max(s["pz"], Pu - _integrar(p, -b1 / 2, b1 / 2, -b2 / 2, b2 / 2))
        s["vx"] = max(s["vx"], _integrar(p, xs, B / 2, -L / 2, L / 2), _integrar(p, -B / 2, -xs, -L / 2, L / 2))
        s["vy"] = max(s["vy"], _integrar(p, -B / 2, B / 2, ys, L / 2), _integrar(p, -B / 2, B / 2, -L / 2, -ys))
        s["mx"] = max(s["mx"], _integrar(p, c1 / 2, B / 2, -L / 2, L / 2, lambda x, y: x - c1 / 2),
                      _integrar(p, -B / 2, -c1 / 2, -L / 2, L / 2, lambda x, y: -c1 / 2 - x))
        s["my"] = max(s["my"], _integrar(p, -B / 2, B / 2, c2 / 2, L / 2, lambda x, y: y - c2 / 2),
                      _integrar(p, -B / 2, B / 2, -L / 2, -c2 / 2, lambda x, y: -c2 / 2 - y))
    return s


def _chequear(h, db, B, L, col, mat, op, planos):
    """Chequeos de concreto con la distribución real de presiones. Las
    funciones de concreto reciben la presión uniforme equivalente que da el
    mismo Vu o Mu."""
    d = concreto.peralte_efectivo(h, op.recubrimiento, db)
    s = _solicitaciones(planos, B, L, col.c1, col.c2, d)
    b1, b2 = col.c1 + d, col.c2 + d

    def equivalente(valor, base):
        return valor / base if base > 0 else 0.0
    pz = concreto.punzonamiento(equivalente(s["pz"], B * L - b1 * b2), B, L, col.c1, col.c2, d, mat.fc, mat.lam)
    if any(Mux or Muy for _, Mux, Muy, _ in planos):
        # C.11.11.7: el momento de la columna se transfiere en parte por excentricidad del
        # cortante; se toma el momento completo de la columna (conservador) en cada combinación.
        esfuerzos = [concreto.esfuerzo_punzonamiento(Pu - _integrar(p, -b1 / 2, b1 / 2, -b2 / 2, b2 / 2),
                                                     Mux, Muy, col.c1, col.c2, d)
                     for Pu, Mux, Muy, p in planos]
        mayor = max(esfuerzos, key=lambda e: e["vu"])
        phi_vn = pz["phiVc"] / (pz["b0"] * d)  # Ec. C.11-38
        pz.update(mayor, phi_vn=phi_vn, relacion=mayor["vu"] / phi_vn, cumple=mayor["vu"] <= phi_vn)
    vx = concreto.cortante_una_direccion(equivalente(s["vx"], L * ((B - col.c1) / 2 - d)), B, L, col.c1, d,
                                         mat.fc, mat.lam)
    vy = concreto.cortante_una_direccion(equivalente(s["vy"], B * ((L - col.c2) / 2 - d)), L, B, col.c2, d,
                                         mat.fc, mat.lam)
    fx = concreto.acero_flexion(s["mx"], L, d, h, mat.fc, mat.fy)
    fy = concreto.acero_flexion(s["my"], B, d, h, mat.fc, mat.fy)
    return d, pz, vx, vy, fx, fy


def disenar_zapata(
    cargas: Cargas,
    columna: Columna,
    q_adm: Optional[float] = None,
    suelo: Optional[ParametrosSuelo] = None,
    materiales: Materiales = Materiales(),
    opciones: Opciones = Opciones(),
    h_max: float = 2.0,
    perfil: Optional[PerfilSuelo] = None,
    FS: float = 3.0,
) -> ResultadoZapata:
    """Diseña la zapata. Indique solo una de estas tres opciones:
    - `q_adm` [kPa], dada por el estudio de suelos;
    - `suelo` (ParametrosSuelo), suelo homogéneo con NF profundo;
    - `perfil` (PerfilSuelo), estratos y nivel freático, con factor de seguridad `FS`.
    """
    if sum(x is not None for x in (q_adm, suelo, perfil)) != 1:
        raise ValueError("Indique solo uno de q_adm, suelo o perfil")
    P, Mx, My = cargas.servicio()

    def calcular_capacidad(B, L):
        if suelo is not None:
            return capacidad_portante(suelo, B, L, opciones.Df)
        return capacidad_portante_perfil(perfil, B, L, opciones.Df, FS)

    q_func = None
    if q_adm is None:
        q_func = lambda B, L: calcular_capacidad(B, L)["q_adm"]
    planta = dimensionar_planta(
        P, Mx, My, q_adm=q_adm, q_adm_func=q_func,
        gamma_prom=opciones.gamma_prom, Df=opciones.Df,
        relacion_LB=opciones.relacion_LB,
        B_min=max(0.80, columna.c1 + 0.30),
        contacto_min=opciones.contacto_min,
    )
    B, L = planta["B"], planta["L"]
    if L < columna.c2 + 0.30:
        L = round(columna.c2 + 0.30, 2)
        q_max, q_min, contacto = presiones_suelo(P, Mx, My, B, L)
        planta.update(L=L, q_max=q_max, q_min=q_min, contacto=contacto)
    # Si las barras de un lado no alcanzan a anclarse ni con gancho, se agranda
    # ese lado 5 cm y se repite el diseño estructural.
    crecio = False
    while True:
        e = _estructura(cargas, columna, materiales, opciones, h_max, B, L)
        lados = {f["marca"][0] for f in e["filas"] if not f["anclaje"]["cumple"]}
        if not lados or max(B, L) >= 10.0 - 1e-9:
            break
        crecio = True
        if "X" in lados:
            B = round(B + 0.05, 3)
        if "Y" in lados:
            L = round(L + 0.05, 3)
    geo = calcular_capacidad(B, L) if q_adm is None else None
    if crecio:
        q_max, q_min, contacto = presiones_suelo(P, Mx, My, B, L)
        planta.update(B=B, L=L, q_max=q_max, q_min=q_min, contacto=contacto)
        if geo:
            planta.update(q_adm=geo["q_adm"], q_ef=geo["q_adm"] - opciones.gamma_prom * opciones.Df)

    avisos = list(geo.get("avisos", [])) if geo else []
    if crecio:
        avisos.append("Se agrandó la zapata para que el refuerzo alcance a anclarse (C.12.2.2 y C.12.5.2).")
    if Mx or My:
        avisos.append("Con momentos, el cortante y la flexión se calcularon con la distribución real de presiones "
                      "(trapezoidal, o triangular si hay contacto parcial). En el punzonamiento se sumó el esfuerzo "
                      "por la transferencia del momento de la columna por excentricidad del cortante (C.11.11.7).")
    if planta["contacto"] < 1:
        avisos.append(f"La resultante de servicio sale del núcleo central: solo el {100 * planta['contacto']:.0f} % "
                      "de la base queda en contacto con el suelo (q_max sin tracción en el suelo).")
    if e["banda"]:
        avisos.append("Zapata rectangular: distribuir el acero corto según C.15.4.4.2 (ver banda).")
    if any(not f["anclaje"]["cumple"] for f in e["filas"]):
        avisos.append("Anclaje insuficiente: usar barras de menor diámetro o aumentar la zapata.")
    avisos.append("Pendiente: transferencia de fuerzas en la base de la columna (C.15.8).")

    asent = None
    if perfil is not None:
        asent, avisos_asent = _asentamientos(perfil, P, B, L, opciones)
        avisos += avisos_asent

    return ResultadoZapata(B=B, L=L, h=e["h"], d=e["d"], planta=planta, combinacion=e["combinacion"],
                           qu=e["qu"], punzonamiento=e["pz"], cortante_x=e["vx"], cortante_y=e["vy"],
                           flexion_x=e["fx"], flexion_y=e["fy"], refuerzo_x=e["rx"], refuerzo_y=e["ry"],
                           banda=e["banda"], geotecnia=geo, despiece=e["filas"], cantidades=e["cant"],
                           avisos=avisos, asentamientos=asent)


def _estructura(cargas, columna, materiales, opciones, h_max, B, L) -> dict:
    """Diseño estructural de una zapata de B x L: presión última, altura h,
    refuerzo, banda central y despiece."""
    combinacion, qu = _presion_ultima(cargas, B, L)
    planos = _planos_ultimos(cargas, B, L)

    db = barras.BARRAS[opciones.barra_supuesta][0]
    h = opciones.h_inicial
    while h <= h_max + 1e-9:
        d, pz, vx, vy, fx, fy = _chequear(h, db, B, L, columna, materiales, opciones, planos)
        ok = (d >= 0.15 and pz["cumple"] and vx["cumple"] and vy["cumple"]
              and fx["cumple"] and fy["cumple"])
        if ok:
            rx = barras.seleccionar_barras(fx["As"], L, h, opciones.recubrimiento)
            ry = barras.seleccionar_barras(fy["As"], B, h, opciones.recubrimiento)
            db_real = max(rx["db"], ry["db"])
            if db_real > db + 1e-6:
                db = db_real  # recalcular d con la barra realmente usada
                continue
            break
        h = round(h + 0.05, 3)
    else:
        raise ValueError(f"No se encontró una altura h <= {h_max} m que cumpla")

    banda = None
    if abs(B - L) > 1e-6:
        corto, largo = min(B, L), max(B, L)
        flex_corta = fx if B < L else fy  # barras que cubren la luz corta
        frac = concreto.fraccion_banda_central(B, L)
        As_banda = frac * flex_corta["As"]
        As_ext = (flex_corta["As"] - As_banda) / 2
        ancho_ext = (largo - corto) / 2
        banda = {
            "fraccion": frac,
            "ancho_banda": corto,
            "refuerzo_banda": barras.seleccionar_barras(As_banda, corto + 2 * opciones.recubrimiento, h,
                                                        opciones.recubrimiento),
            "refuerzo_exterior": barras.seleccionar_barras(As_ext, ancho_ext + opciones.recubrimiento, h,
                                                           opciones.recubrimiento),
        }
    # Despiece: barras paralelas a B (cubren el lado B) y paralelas a L
    m = materiales
    rec = opciones.recubrimiento

    def filas_direccion(marca, ref, lado, c, es_corta):
        if banda and es_corta:
            rb, re_ = banda["refuerzo_banda"], banda["refuerzo_exterior"]
            return [despiece.fila_despiece(f"{marca}1", rb["n"], rb["barra"], lado, c, rec, m.fc, m.fy, m.lam),
                    despiece.fila_despiece(f"{marca}2", 2 * re_["n"], re_["barra"], lado, c, rec, m.fc, m.fy, m.lam)]
        return [despiece.fila_despiece(marca, ref["n"], ref["barra"], lado, c, rec, m.fc, m.fy, m.lam)]

    filas = (filas_direccion("X", rx, B, columna.c1, B < L)
             + filas_direccion("Y", ry, L, columna.c2, L < B))
    cant = despiece.cantidades(filas, B, L, h)
    return {"combinacion": combinacion, "qu": qu, "h": h, "d": d, "pz": pz, "vx": vx, "vy": vy,
            "fx": fx, "fy": fy, "rx": rx, "ry": ry, "banda": banda, "filas": filas, "cant": cant}


def _asentamientos(perfil: PerfilSuelo, P: float, B: float, L: float, op: Opciones):
    """Asentamiento inmediato y por consolidación con la presión de servicio.
    Devuelve (diccionario o None, lista de avisos)."""
    q = P / (B * L) + op.gamma_prom * op.Df
    avisos = []
    Se = Sc = None
    try:
        Se = asentamiento_schmertmann(perfil, B, L, op.Df, q)["Se"]
    except ValueError as e:
        avisos.append(f"Asentamiento inmediato no calculado: {e}.")
    if any(e.Cc is not None for e in perfil.estratos):
        Sc = asentamiento_consolidacion(perfil, B, L, op.Df, q)["Sc"]
    if Se is None and Sc is None:
        return None, avisos
    total = (Se or 0.0) + (Sc or 0.0)
    cumple = None if op.asentamiento_max is None else total <= op.asentamiento_max + 1e-9
    if cumple is False:
        avisos.append("El asentamiento supera el máximo: aumentar B o mejorar el suelo.")
    return {"q": q, "Se": Se, "Sc": Sc, "total": total, "maximo": op.asentamiento_max,
            "cumple": cumple}, avisos
