# geotecnia-nsr10

[![Pruebas](https://github.com/Mogi29/geotecnia-nsr10/actions/workflows/pruebas.yml/badge.svg)](https://github.com/Mogi29/geotecnia-nsr10/actions/workflows/pruebas.yml)

Librería en Python para el **diseño geotécnico** según la **NSR-10**, con interfaz web en Streamlit. Se organiza por módulos que comparten la misma descripción del suelo: cimentaciones superficiales, asentamientos, empujes, muros, taludes, pilotes y licuación.

El primer módulo, ya completo, es el diseño geotécnico y estructural de **zapatas aisladas** de concreto reforzado (Título C). En una sola herramienta junta lo que normalmente se hace en hojas separadas: capacidad portante del suelo, dimensionamiento en planta, chequeos de cortante y flexión, y selección del refuerzo.

## Qué hace

| Etapa | Método | Referencia |
|---|---|---|
| Capacidad portante | Ecuación general de Meyerhof, factores de De Beer (forma) y Hansen (profundidad), Nγ de Vesić | Das, cap. 3 |
| Nivel freático en la capacidad | Sobrecarga q = σ'(Df) y γ efectivo promedio entre Df y Df + B, que reproduce los tres casos de Das | Das, cap. 3 |
| SPT: correcciones | N60 por energía, perforación, muestreador y longitud de barras; (N1)60 con CN de Liao y Whitman (≤ 1.7) | Skempton (1986), Youd et al. (2001) |
| SPT: correlaciones | φ (Hatanaka y Uchida), Dr (Skempton), su (Stroud), Es de arenas (Kulhawy y Mayne) | Ver `ensayos/spt.py` |
| Incremento de esfuerzo | Boussinesq integrado sobre el rectángulo (Newmark) en cualquier punto, y método 2:1 | Das, esfuerzos en una masa de suelo |
| Asentamiento inmediato | Schmertmann (1978) con E por estrato, C1, C2 y diagrama Iz para L/B entre 1 y 10 | Das, asentamientos |
| Consolidación primaria | Arcillas NC y OC (OCR) por subcapas, con Δσ de Boussinesq bajo el centro | Terzaghi; Das, consolidación |
| Tiempo de consolidación | Tv(U) y U(Tv) (serie exacta) | Terzaghi |
| Coeficientes de empuje | Reposo (Jaky, con OCR), Rankine (relleno horizontal e inclinado), Coulomb, Mononobe-Okabe | Das, presión lateral de tierras |
| Diagrama de empuje | Rankine activo o pasivo sobre el perfil, con cohesión, nivel freático y sobrecarga; empuje total y brazo | Das, presión lateral de tierras |
| Estabilidad de taludes | Dovelas con Fellenius y Bishop simplificado, arco exacto en la base, presión de poros; búsqueda del círculo crítico en malla refinada (círculos de pie, de cara y de base) | Das, estabilidad de taludes |
| Dimensionamiento en planta | Cargas de servicio, presión admisible efectiva `q_adm − γ·Df`, presiones trapezoidales con momentos | — |
| Combinaciones últimas | 1.4D y 1.2D + 1.6L | NSR-10 B.2.4 |
| Punzonamiento | Mínimo de las tres ecuaciones, φ = 0.75; perímetro y αs según columna interna (40), de borde (30) o esquinera (20) | NSR-10 C.11.11.2.1 |
| Cortante en una dirección | Sección crítica a *d* de la cara de la columna | NSR-10 C.11.2.1.1 |
| Flexión | Bloque de Whitney, φ = 0.90, chequeo εt ≥ 0.005 | NSR-10 C.10.2, C.10.3, C.9.3.2 |
| Refuerzo mínimo y separación | 0.0018·b·h, s ≤ min(3h, 45 cm) | NSR-10 C.7.12, C.10.5.4 |
| Zapatas rectangulares | Fracción 2/(β+1) en la banda central | NSR-10 C.15.4.4.2 |
| Peralte mínimo | d ≥ 15 cm | NSR-10 C.15.7 |
| Anclaje del refuerzo | Barra recta si ld cabe desde la cara de la columna; si no, gancho a 90° (ldh, extensión 12db) | NSR-10 C.12.2.2, C.12.5.2, C.7.1.2, C.15.6 |
| Despiece y cantidades | Cartilla de hierros (marca, cantidad, longitud, forma, peso), kg de acero, m³ de concreto y cuantía | Masa nominal NTC 2289 |

La altura `h` se busca automáticamente: es la mínima, en múltiplos de 5 cm, que cumple todos los chequeos.

## Instalación

```bash
git clone https://github.com/Mogi29/geotecnia-nsr10.git
cd geotecnia-nsr10
pip install -e ".[app,dev]"
```

## Uso

### Desde Python

```python
from geotecnia_nsr10.superficiales import Cargas, Columna, Opciones, disenar_zapata

r = disenar_zapata(
    cargas=Cargas(PD=600, PL=300),   # kN
    columna=Columna(0.40, 0.40),     # m
    q_adm=250,                       # kPa, del estudio de suelos
    opciones=Opciones(Df=1.5),
)
print(r.resumen())
```

Salida:

```
ZAPATA AISLADA - NSR-10
Dimensiones: B = 2.05 m, L = 2.05 m, h = 0.45 m (d = 0.359 m)
Servicio: q_max = 214.2 kPa <= q_ef = 220.0 kPa; q_min = 214.2 kPa
Presión última (1.2D+1.6L): qu = 285.5 kPa
Punzonamiento: Vu = 1035.5 kN, phiVc = 1236.7 kN (0.84)
...
Refuerzo paralelo a B (x): 13 barras #4 cada 16 cm (As = 1677 mm2)
...
DESPIECE
Marca  Cant.  Barra  Long. [m]          Forma  Peso [kg]
--------------------------------------------------------
X         13     #4       1.90          recta       24.6
Y         13     #4       1.90          recta       24.6
--------------------------------------------------------
Acero: 49.1 kg | Concreto: 1.89 m3 | Cuantía: 26.0 kg/m3

CUMPLE
```

Si no tienes `q_adm`, puedes pasar los parámetros del suelo y la herramienta calcula la capacidad portante según el tamaño de la zapata:

```python
from geotecnia_nsr10.superficiales import ParametrosSuelo
r = disenar_zapata(Cargas(500, 250), Columna(0.5, 0.3),
                   suelo=ParametrosSuelo(c=10, phi=28, gamma=18, FS=3))
```

Si hay nivel freático o varios estratos, pasa un perfil de suelo (ver la sección siguiente). La capacidad portante usa el estrato de apoyo y el nivel freático:

```python
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo
arena = PerfilSuelo([Estrato(10.0, gamma=18, gamma_sat=20, phi=30)], nivel_freatico=2.0)
r = disenar_zapata(Cargas(600, 300), Columna(0.4, 0.4), perfil=arena, FS=3,
                   opciones=Opciones(Df=1.0))
```

```
Capacidad portante: q = 18.0 kPa, gamma_eq = 14.20 kN/m3, q_ult = 785.8 kPa, q_adm = 261.9 kPa (FS = 3)
Nivel freático: NF a 1.00 m bajo la base, menos que B (caso II)
```

Más casos en [`ejemplos/ejemplo_basico.py`](ejemplos/ejemplo_basico.py).

### Perfil de suelo

El perfil estratigráfico es la descripción del suelo que usarán todos los módulos. Calcula el esfuerzo total, la presión de poros hidrostática y el esfuerzo efectivo a cualquier profundidad:

```python
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo

perfil = PerfilSuelo(
    estratos=[
        Estrato(espesor=3.0, gamma=16.5, nombre="Arena seca"),
        Estrato(espesor=4.0, gamma=17.5, gamma_sat=19.25, phi=32, nombre="Arena saturada"),
        Estrato(espesor=5.0, gamma=17.0, gamma_sat=18.0, c=25, nombre="Arcilla"),
    ],
    nivel_freatico=3.0,
)
print(perfil.resumen())
```

```
  z [m]  sigma [kPa]   u [kPa]  sigma_ef [kPa]
   0.00          0.0       0.0             0.0
   3.00         49.5       0.0            49.5
   7.00        126.5      39.2            87.3
  12.00        216.5      88.3           128.2
```

Ver [`ejemplos/ejemplo_perfil.py`](ejemplos/ejemplo_perfil.py).

### Sondeo SPT

Corrige los golpes de campo y estima parámetros. Usa el perfil para el esfuerzo efectivo y para decidir si el estrato es granular (φ, Dr) o cohesivo (su):

```python
from geotecnia_nsr10.ensayos import SondeoSPT

sondeo = SondeoSPT(perfil, golpes=[(1.5, 10), (3.0, 15), (7.0, 12)], eficiencia=45)
print(sondeo.resumen())
sondeo.promedio("N60", 1.0, 4.0)   # N60 promedio entre 1 y 4 m
```

### Asentamientos

Los estratos aceptan parámetros de deformación opcionales: `E` (asentamiento inmediato) y `Cc`, `Cr`, `e0`, `ocr`, `cv` (consolidación).

```python
from geotecnia_nsr10.asentamientos import (asentamiento_consolidacion, asentamiento_schmertmann,
                                           tiempo_consolidacion)

perfil = PerfilSuelo(
    [Estrato(2, 18, phi=30, E=25000, nombre="Arena"),
     Estrato(4, 17, gamma_sat=18, Cc=0.3, Cr=0.05, e0=0.9, ocr=1.5, nombre="Arcilla"),
     Estrato(4, 20, E=80000, nombre="Grava")],
    nivel_freatico=2,
)
asentamiento_consolidacion(perfil, B=2, L=2, Df=1, q=150)["Sc"]   # m, bajo el centro
tiempo_consolidacion(U=0.9, Hdr=2, cv=1.5)                         # años
```

### Empujes de tierra

```python
from geotecnia_nsr10.empujes import empuje_mononobe_okabe, empuje_rankine, ka_coulomb

empuje_rankine(perfil, H=4, sobrecarga=10)   # {'P': kN/m, 'P_suelo', 'P_agua', 'y': brazo desde la base}
ka_coulomb(phi=30, delta=20)                 # 0.2973
empuje_mononobe_okabe(gamma=18, H=5, phi=30, kh=0.2)   # PAE, Pa y el incremento sísmico
```

### Estabilidad de taludes

El perfil se mide desde la corona; el pie está en (0, 0) y la masa desliza hacia la izquierda.

```python
from geotecnia_nsr10.taludes import Talud, buscar_circulo_critico

talud = Talud(H=10, beta=30, perfil=PerfilSuelo(
    [Estrato(30, 18, gamma_sat=20, c=10, phi=25)], nivel_freatico=12))
r = buscar_circulo_critico(talud, metodo="bishop")
r["FS"], r["circulo"]          # factor de seguridad y círculo crítico (xc, yc, R)
```

### Interfaz web

```bash
streamlit run app.py
```

Muestra la planta con el perímetro crítico de punzonamiento, la tabla de chequeos, el refuerzo, el despiece con cantidades de obra y la memoria de cálculo.

La presión admisible se puede ingresar de tres formas: dada por el estudio de suelos, calculada con un suelo homogéneo (c, φ, γ) o calculada con un **perfil de suelo**. En este último modo los estratos se editan en una tabla (se pueden agregar filas), se indica el nivel freático y la app muestra la capacidad portante, el caso de nivel freático, la columna estratigráfica con la zapata y los diagramas de esfuerzo total, presión de poros y esfuerzo efectivo.

La página **Taludes** (menú lateral) analiza un talud con perfil de estratos horizontales y nivel freático: busca el círculo crítico con Bishop simplificado o Fellenius, compara el FS con el mínimo requerido, muestra el FS de los dos métodos sobre el mismo círculo y dibuja los estratos, el nivel freático, las dovelas y la superficie de falla.

## Validación

Las pruebas (`pytest`) comparan los resultados contra valores conocidos:

| Prueba | Valor esperado | Fuente |
|---|---|---|
| Nc, Nq, Nγ para φ = 0°, 20°, 30°, 35° | 30.14 / 18.40 / 22.40 (φ = 30°) | Tabla de Das |
| qu en arcilla no drenada, c = 50 kPa, B = 2 m, Df = 1 m | 386.4 kPa | Cálculo manual |
| Punzonamiento, columna 40×40, d = 40 cm, f'c = 21 MPa | φVc = 1451.8 kN | Cálculo manual |
| Acero a flexión, Mu = 200 kN·m, b = 1 m, d = 50 cm | As = 1086 mm² y φMn = Mu | Equilibrio de la sección |
| Dimensiones con P = 1000 kN, q_adm = 250 kPa | B = 2.15 m | Cálculo manual |
| Altura mínima | Con h − 5 cm falla algún chequeo | — |
| Perímetro crítico, columna 40×40, d = 40 cm | b0 = 3.2 m (interna), 2.0 m (borde), 1.2 m (esquinera) | Geometría |
| Longitud de desarrollo #4, f'c = 21, fy = 420 | ld = 554 mm, ldh = 279 mm | Cálculo manual |
| Perfil de 3 estratos con NF a 3 m, esfuerzos a 12 m | σ = 216.5 kPa, u = 88.29 kPa, σ' = 128.21 kPa | Cálculo manual |
| Nivel freático dentro de un estrato (NF a 2 m, z = 5 m) | σ = 94.0 kPa, σ' = 64.57 kPa | Cálculo manual |
| Arena φ = 30°, zapata 2×2, Df = 1 m, NF profundo / a 2 m / a 0.5 m | qu = 839.8 / 787.3 / 605.1 kPa | Casos III, II y I de Das, cálculo manual |
| Arcilla c = 50 kPa bajo el NF, relleno de 1 m, zapata 2×2 | qu = 385.4 kPa | Cálculo manual |
| SPT: N = 20, Er = 45 %, barras de 5 m, σ' = 50 kPa | N60 = 12.75, (N1)60 = 18.03, φ = 38.99° | Cálculo manual |
| Factor de influencia bajo la esquina, m = n = 1 / m = 2, n = 1 / m = n = 0.5 | 0.1752 / 0.1999 / 0.0840 | Tabla de Newmark |
| Schmertmann: zapata 2×2, Df = 1, q = 200 kPa, E = 20 MPa | Se = 12.97 mm | Cálculo manual (área del diagrama Iz) |
| Consolidación NC: H = 4 m, Cc = 0.3, e0 = 0.9, σ'0 = 60, Δσ = 40 kPa | S = 140.1 mm (OC con σ'p = 80: 74.4 mm) | Cálculo manual |
| Factor tiempo para U = 50 % y 90 % | Tv = 0.197 y 0.848 | Valores clásicos de Terzaghi |
| Empuje activo, arena φ = 30°, H = 6 m (seca / NF a 3 m) | 108 kN/m a 2.00 m / 140.43 kN/m a 1.77 m | Cálculo manual |
| Empuje activo, arcilla c = 10 kPa, H = 6 m | 215.11 kN/m (zona de tracción z0 = 1.11 m) | Cálculo manual |
| Coulomb φ = 30°, δ = 20° / Mononobe-Okabe φ = 30°, kh = 0.2 | Ka = 0.2973 / KAE = 0.4733 | Cálculo manual |
| Talud en arcilla φ = 0, círculo crítico, β = 90° / 60° | m = c/(F γ H) = 0.261 / 0.191 (diferencia < 1 %) | Número de estabilidad de Taylor (1937) |
| Talud en arena seca φ = 30°, β = 26.57° | FS = 1.1545 (talud infinito: 1.1547) | tan φ / tan β |
| Círculo fijo con φ = 0 | FS de las dovelas = FS exacto por integración del área | Integración independiente |

```bash
pytest -v
```

## Estructura

```
geotecnia_nsr10/
  suelo/                 descripción del suelo común a todos los módulos
    perfil.py            estratos, nivel freático, esfuerzos totales y efectivos
  ensayos/
    spt.py               correcciones del SPT y correlaciones
  asentamientos/
    esfuerzos.py         incremento de esfuerzo (Boussinesq y 2:1)
    inmediato.py         Schmertmann
    consolidacion.py     consolidación primaria y tiempo
  empujes/
    coeficientes.py      K0, Rankine, Coulomb, Mononobe-Okabe
    presiones.py         diagrama de presión lateral y empuje sobre el perfil
  taludes/
    circular.py          dovelas, Fellenius, Bishop y búsqueda del círculo crítico
  superficiales/         cimentaciones superficiales
    capacidad.py         capacidad portante
    dimensionamiento.py  dimensiones en planta y presiones de contacto
    diseno.py            flujo completo de la zapata y memoria de cálculo
  estructural/           concreto reforzado, común a zapatas, muros y dados
    concreto.py          punzonamiento, cortante, flexión, acero mínimo
    barras.py            barras #4 a #8, masa por metro y selección de separación
    despiece.py          anclaje, cartilla de hierros y cantidades de obra
tests/                   pruebas con pytest
ejemplos/              scripts de ejemplo
app.py                 interfaz en Streamlit (zapatas)
pages/2_Taludes.py     página de estabilidad de taludes
utilidades_app.py      tabla de estratos y colores comunes a las páginas
```

## Supuestos y limitaciones

- Zapata aislada rectangular, columna rectangular centrada, concreto de peso normal.
- Carga sin inclinación en la capacidad portante. Con `ParametrosSuelo` se supone suelo homogéneo y nivel freático profundo; con `PerfilSuelo` se tienen en cuenta el nivel freático y el estrato de apoyo, pero si hay un cambio de estrato entre Df y Df + B solo se emite un aviso (no se aplica Meyerhof y Hanna).
- Con momentos, la resultante debe quedar dentro del núcleo central (q_min ≥ 0). Para el diseño estructural se usa la presión última máxima como uniforme, lo que es conservador.
- `d` es el promedio de las dos capas de refuerzo.
- El diseño completo es para columna centrada (interna). El punzonamiento para columnas de borde y esquineras ya está disponible en `concreto.punzonamiento(..., posicion=...)`, sin la transferencia de momento por excentricidad del cortante (C.11.11.7); se integrará con las zapatas medianeras.
- Los asentamientos solo se calculan con `perfil=`: inmediato si los estratos de la zona de influencia tienen `E`, y por consolidación si hay estratos con `Cc`. Se usa la presión de servicio q = P/(B·L) + γ_prom·Df y se verifican contra `Opciones(asentamiento_max=...)` si se da. No hay asentamiento diferencial entre zapatas.
- **Todavía no se verifican** la transferencia de fuerzas en la base de la columna (C.15.8) ni las solicitaciones sísmicas o de vigas de amarre.

Esta herramienta es de apoyo académico y profesional. Los resultados deben ser revisados por un ingeniero responsable.

## Hoja de ruta

- [x] Longitud de desarrollo y ganchos
- [x] Despiece y cantidades de obra
- [x] Punzonamiento para columnas de borde y esquineras
- [ ] Modo revisión (verificar dimensiones dadas)
- [ ] Presión con excentricidad grande (contacto parcial)
- [ ] Cuadro de varias zapatas de un proyecto
- [ ] Unidades tonf y kgf/cm²
- [ ] Aplastamiento en la base de la columna
- [x] Asentamientos elásticos (Schmertmann) y por consolidación, con tiempo
- [x] Asentamientos dentro del diseño de la zapata y en la app
- [ ] Presión trapezoidal real en el diseño a flexión y cortante
- [ ] Exportar la memoria de cálculo a PDF y la cartilla de hierros a Excel
- [ ] Zapatas medianeras y combinadas
- [ ] Muros de contención en voladizo

Módulos geotécnicos planeados, en orden:

- [x] Perfil de suelo común (estratos, nivel freático, esfuerzos efectivos)
- [x] Usar el perfil de suelo en la capacidad portante (nivel freático y estrato de apoyo)
- [ ] Capacidad portante en suelos estratificados (Meyerhof y Hanna)
- [x] Perfil de suelo en la app
- [x] Ensayos de campo: correcciones y correlaciones de SPT
- [ ] Ensayos de campo: CPT (Robertson)
- [x] Empujes de tierra (Rankine, Coulomb, Mononobe-Okabe)
- [x] Estabilidad de taludes (Fellenius, Bishop simplificado, círculo crítico)
- [x] Taludes en la app (círculo crítico dibujado)
- [ ] Taludes: nivel freático inclinado, sobrecargas y sismo pseudoestático
- [ ] Capacidad de pilotes
- [ ] Potencial de licuación (NSR-10 Título H)

## Licencia

MIT
