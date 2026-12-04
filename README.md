# geotecnia-nsr10

[![Pruebas](https://github.com/Mogi29/geotecnia-nsr10/actions/workflows/pruebas.yml/badge.svg)](https://github.com/Mogi29/geotecnia-nsr10/actions/workflows/pruebas.yml)

Librería en Python para el **diseño geotécnico** según la **NSR-10**, con interfaz web en Streamlit. Se organiza por módulos que comparten la misma descripción del suelo: cimentaciones superficiales, asentamientos, empujes, muros, taludes, pilotes y licuación.

Módulos completos:

- **Zapatas aisladas** de concreto reforzado (Títulos H y C): capacidad portante, dimensionamiento en planta, cortante, flexión, refuerzo, despiece y asentamientos.
- **Muros de contención** en voladizo y de gravedad: empujes, volcamiento, deslizamiento, capacidad portante, condición sísmica y diseño estructural del muro en voladizo.
- **Pilotes**: capacidad axial de un pilote individual por punta y fricción con los factores de seguridad de la NSR-10 (H.4.7), fricción negativa, asentamiento elástico y carga lateral.
- **Grupos de pilotes**: capacidad del grupo (NSR-10 H.4.4.1: suma de los pilotes, bloque y eficiencia), reparto de la carga con el dado rígido, asentamiento del grupo y diseño estructural del dado y de los pilotes (C.15).
- **Pantallas**: tablestacas en arena en voladizo o ancladas con soporte libre: profundidad de empotramiento, fuerza en el ancla, momento máximo y módulo de sección (Das, cap. 9).
- **Licuación**: factor de seguridad contra la licuación en cada ensayo SPT o lectura del CPT (Youd et al., 2001; Robertson y Wride, 1998), con el tamizado de la NSR-10 (H.10.2.2.2).
- **Empujes de tierras**, **estabilidad de taludes**, **ensayos SPT y CPT** y **asentamientos**, sobre un perfil de suelo con nivel freático.

La interfaz web reúne los módulos en un menú lateral y trae una ayuda en tres niveles: el signo ? de cada dato, un botón ? en cada cuadro que abre la teoría y una página de ayuda con buscador.

## Qué hace

| Etapa | Método | Referencia |
|---|---|---|
| Capacidad portante | Ecuación general de Meyerhof, factores de De Beer (forma) y Hansen (profundidad), Nγ de Vesić | Das, cap. 3 |
| Nivel freático en la capacidad | Sobrecarga q = σ'(Df) y γ efectivo promedio entre Df y Df + B, que reproduce los tres casos de Das | Das, cap. 3 |
| SPT: correcciones | N60 por energía, perforación, muestreador y longitud de barras; (N1)60 con CN de Liao y Whitman (≤ 1.7) | Skempton (1986), Youd et al. (2001) |
| SPT: correlaciones | φ (Hatanaka y Uchida), Dr (Skempton), su (Stroud), Es de arenas (Kulhawy y Mayne) | Ver `ensayos/spt.py` |
| CPT: clasificación | qt corregida por u2; Qtn, Fr y Bq con el exponente n iterado; índice Ic y zonas SBTn | Robertson (1990, 2009); Robertson y Cabal |
| CPT: correlaciones | su con Nkt, OCR con k = 0.33 (Ic ≥ 2.6); φ' de Kulhawy y Mayne, Dr y E' (Ic < 2.6) | Robertson y Cabal |
| Perfil de diseño | c, φ y E promediados del SPT o del CPT en cada estrato (granular o fino según la mayoría de las lecturas) | `ensayos/interpretacion.py` |
| Licuación | CSR con rd de Liao y Whitman; (N1)60cs por finos; CRR7.5, MSF de Idriss y Kσ de Hynes y Olsen; FS = CRR7.5 MSF Kσ / CSR; sin evaluar los ensayos sobre el NF, en suelos cohesivos o con (N1)60cs ≥ 30 | Youd et al. (2001); NSR-10 H.7.4.5 y H.10.2.2.2 |
| Licuación con el CPT | Qtn,cs = Kc Qtn con Kc(Ic); CRR7.5 de Robertson y Wride; mismos CSR, MSF y Kσ; sin evaluar Ic > 2.6 ni Qtn,cs ≥ 160 | Robertson y Wride (1998); Youd et al. (2001) |
| Incremento de esfuerzo | Boussinesq integrado sobre el rectángulo (Newmark) en cualquier punto, y método 2:1 | Das, esfuerzos en una masa de suelo |
| Asentamiento inmediato | Schmertmann (1978) con E por estrato, C1, C2 y diagrama Iz para L/B entre 1 y 10 | Das, asentamientos |
| Consolidación primaria | Arcillas NC y OC (OCR) por subcapas, con Δσ de Boussinesq bajo el centro; zona de influencia limitada opcionalmente a Δσ ≥ f σ'0 | Terzaghi; Das, consolidación |
| Tiempo de consolidación | Tv(U) y U(Tv) (serie exacta); curva S(t) con cv y Hdr de cada estrato compresible (drenaje simple o doble) | Terzaghi |
| Coeficientes de empuje | Reposo (Jaky, con OCR), Rankine (relleno horizontal e inclinado), Coulomb, Mononobe-Okabe | Das, presión lateral de tierras |
| Diagrama de empuje | Rankine activo o pasivo sobre el perfil, con cohesión, nivel freático y sobrecarga; empuje total y brazo | Das, presión lateral de tierras |
| Estabilidad de taludes | Dovelas con Fellenius, Bishop simplificado y Spencer (equilibrio completo, θ de las fuerzas entre dovelas), arco exacto en la base, presión de poros; búsqueda del círculo crítico en malla refinada (círculos de pie, de cara y de base) | Das, estabilidad de taludes |
| Muros: empuje | Rankine sobre el trasdós virtual (voladizo) o Coulomb sobre la cara trasera (gravedad), con relleno inclinado, sobrecarga uniforme y sobrecarga en franja (elasticidad, Jarquio); incremento sísmico de Mononobe-Okabe a 0.6H e inercia del muro | Das, muros de contención; NSR-10 H.6.8 y H.5.2.5 |
| Muros: estabilidad | Volcamiento (MR/Mo y e/B), deslizamiento sin empuje pasivo, presiones de contacto (trapecio o triángulo) y capacidad portante con carga excéntrica e inclinada (B' = B − 2e) | NSR-10 Tabla H.6.9-1, H.6.7 y Tabla H.4.7-1 |
| Muros en voladizo: diseño | Pantalla, puntera y talón a flexión y cortante con 1.2D + 1.6H + 1.6L y 0.9D + 1.0E + 1.6H; acero horizontal de la pantalla y de repartición de la base | NSR-10 B.2.4, C.14.1.2, C.14.3, C.7.12 |
| Pantallas (tablestacas) | Arena con Rankine: voladizo (ecuación de cuarto grado) y anclada con soporte libre (cúbica); fuerza en el ancla, momento máximo integrando el diagrama de presión neta | Das, cap. 9 (secciones 9.4 y 9.9) |
| Pilotes: punta | Meyerhof (Nq* con el límite ql) y Vesić (índice de rigidez reducido) en arena y en arcilla; correlaciones con el SPT (Meyerhof, Briaud) | Das, cap. 11 |
| Pilotes: fricción | K σ'v tan δ' con profundidad crítica 15D y tan δ' = 2/3 tan φ' de la NSR-10; en arcilla alfa (NSR-10 Ec. H.4.7-3 o Das), beta y lambda; integración exacta por tramos | Das, cap. 11; NSR-10 H.4.7.2 |
| Pilotes: capacidad admisible | Qp/FS punta + Qs/FS fuste − Qn, con fricción negativa sobre el plano neutro | NSR-10 H.4.4, Tablas H.4.7-1 y H.2.4-1 |
| Pilotes: asentamiento | Vesić: acortamiento del pilote, punta y fuste | Das, cap. 11 |
| Pilotes: carga lateral | Viga sobre resortes de Winkler (k = nh z o constante) por elementos finitos, cabeza libre o empotrada; comprobación con Matlock y Reese | Das, cap. 11 |
| Grupos de pilotes: capacidad | La menor de la suma de los pilotes, el bloque que los envuelve (cu Nc* en arcilla) y la suma reducida por eficiencia (Converse-Labarre, Los Angeles, Seiler y Keeney o bloque simplificado) | NSR-10 H.4.4.1; Das, cap. 11 |
| Grupos de pilotes: cargas y asentamiento | Reparto con el dado rígido; asentamiento elástico de Vesić, Meyerhof (SPT) o CPT; consolidación con la carga a 2L/3 repartida 2:1 | NSR-10 H.4.4.1, H.4.8.4 y H.4.9; Das, cap. 11 |
| Grupos de pilotes: método de resortes | Dado rígido (u, w, giro) sobre pilotes como vigas sobre resortes de Winkler y resorte axial kv = Q/se; N, H y M en cada cabeza y momento máximo en el fuste | Elementos finitos propios (`pilotes/lateral.py`) |
| Dado sobre pilotes | Punzonamiento de la columna y del pilote más exigido (interior, de borde o de esquina), cortante con la fracción de cada reacción, flexión en la cara de la columna y anclaje del refuerzo del pilote | NSR-10 C.15.2.3, C.15.5.4, C.15.7, C.15.11.2 |
| Pilote: diseño estructural | Esfuerzos axiales máximos, tracción por sismo, cuantía, longitud del refuerzo y estribos (vaciado en sitio o prefabricado) | NSR-10 C.15.11 y Tabla C.15.11-1 |
| Dimensionamiento en planta | Cargas de servicio, presión admisible efectiva `q_adm − γ·Df`, presiones trapezoidales con momentos; con excentricidad grande, contacto parcial sin tracción (exacto en una dirección, numérico en dos) si se acepta con `Opciones(contacto_min=...)` | — |
| Combinaciones últimas | 1.4D y 1.2D + 1.6L | NSR-10 B.2.4 |
| Punzonamiento | Mínimo de las tres ecuaciones, φ = 0.75; perímetro y αs según columna interna (40), de borde (30) o esquinera (20) | NSR-10 C.11.11.2.1 |
| Cortante en una dirección | Sección crítica a *d* de la cara de la columna | NSR-10 C.11.2.1.1 |
| Flexión | Bloque de Whitney, φ = 0.90, chequeo εt ≥ 0.005 | NSR-10 C.10.2, C.10.3, C.9.3.2 |
| Refuerzo mínimo y separación | 0.0020·b·h (fy ≤ 350), 0.0018·b·h (fy = 420), s ≤ min(3h, 45 cm) | NSR-10 C.7.12, C.10.5.4 |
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

### Sondeo CPT

Normaliza cada lectura, la clasifica por Ic y estima parámetros según el comportamiento (granular si Ic < 2.6, fino si no). qc, fs y u2 en kPa:

```python
from geotecnia_nsr10.ensayos import SondeoCPT

cpt = SondeoCPT(perfil, lecturas=[(2.0, 450, 12, 120), (6.0, 9000, 70, 80)], a=0.8, Nkt=14)
print(cpt.resumen())   # qt, Qtn, Fr, Ic, zona, phi, Dr, su y OCR por lectura
```

### Licuación

Factor de seguridad contra la licuación en cada ensayo del sondeo, con amax como fracción de g y el contenido de finos de cada ensayo:

```python
from geotecnia_nsr10.licuacion import evaluar_licuacion

r = evaluar_licuacion(sondeo, amax=0.25, Mw=7.0, finos=[15, 20, 10])
print(r.resumen())
r.cumple, r.licuables                # sin ensayos con FS < FS_min / los que se licúan

from geotecnia_nsr10.licuacion import evaluar_licuacion_cpt
evaluar_licuacion_cpt(cpt, amax=0.25, Mw=7.0)   # con un SondeoCPT (Robertson y Wride, 1998)
```

### Asentamientos

Los estratos aceptan parámetros de deformación opcionales: `E` (asentamiento inmediato) y `Cc`, `Cr`, `e0`, `ocr`, `cv` (consolidación).

```python
from geotecnia_nsr10.asentamientos import (asentamiento_consolidacion, asentamiento_en_el_tiempo,
                                           asentamiento_schmertmann, tiempo_consolidacion)

perfil = PerfilSuelo(
    [Estrato(2, 18, phi=30, E=25000, nombre="Arena"),
     Estrato(4, 17, gamma_sat=18, Cc=0.3, Cr=0.05, e0=0.9, ocr=1.5, cv=1.5, nombre="Arcilla"),
     Estrato(4, 20, E=80000, nombre="Grava")],
    nivel_freatico=2,
)
cons = asentamiento_consolidacion(perfil, B=2, L=2, Df=1, q=150)   # cons["Sc"] en m, bajo el centro
asentamiento_en_el_tiempo(perfil, cons, Df=1, t=1.0)["S"]          # m al cabo de 1 año (drenaje doble)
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

### Muros de contención

El origen está en la punta de la puntera y los momentos se toman respecto a ese punto. Con `kh > 0` se verifica también la condición sísmica, con los factores de seguridad de la Tabla H.6.9-1.

```python
from geotecnia_nsr10.muros import (MuroVoladizo, Relleno, SueloFundacion, disenar_muro_voladizo,
                                   verificar_muro)

muro = MuroVoladizo(altura_pantalla=4.0, espesor_base=0.5, corona=0.25, espesor_pantalla=0.40,
                    puntera=1.0, talon=3.0)
relleno = Relleno(gamma=18, phi=32)
fundacion = SueloFundacion(gamma=18, phi=30, c=20, D=1.2)
r = verificar_muro(muro, relleno, fundacion, sobrecarga=10, kh=0.2)
print(r["estático"].resumen())     # fuerzas, momentos, FS y chequeos con su numeral
print(r["sismo"].cumple)           # True
print(disenar_muro_voladizo(muro, relleno, fundacion, sobrecarga=10, kh=0.2).resumen())
```

```
DISEÑO ESTRUCTURAL DEL MURO EN VOLADIZO (f'c = 21 MPa, fy = 420 MPa)
Pantalla (cara trasera): Mu = 152.1 kN·m/m, Vu = 96.3 kN/m (phiVc = 200.8), d = 34.4 cm, As = 1222 mm2/m -> #4 c/10.0 cm (0.9D + 1.0E + 1.6H (B.2.4-7))
Puntera (cara inferior): Mu = 62.4 kN·m/m, Vu = 72.9 kN/m (phiVc = 244.6), d = 41.9 cm, As = 900 mm2/m -> #4 c/12.5 cm (0.9D + 1.0E + 1.6H (B.2.4-7))
Talón (cara superior): Mu = 220.3 kN·m/m, Vu = 123.5 kN/m (phiVc = 258.3), d = 44.2 cm, As = 1368 mm2/m -> #5 c/12.5 cm (0.9D + 1.0E + 1.6H (B.2.4-7))
...
```

`MuroGravedad` describe un muro de gravedad (cuerpo trapecial sobre una base opcional) y usa Coulomb sobre la cara trasera.

### Pilotes

Capacidad axial de un pilote individual sobre el perfil de suelo, con la punta y la fricción por separado y sus factores de seguridad de la NSR-10. En arcillas no drenadas se pone `phi=0` y `c=cu`.

```python
from geotecnia_nsr10.pilotes import Pilote, analisis_lateral, capacidad_pilote
from geotecnia_nsr10.suelo import Estrato, PerfilSuelo

perfil = PerfilSuelo([Estrato(6, 16, 16.5, c=25, nombre="Arcilla blanda"),
                      Estrato(16, 19, 20, phi=34, E=50000, nombre="Arena densa")], nivel_freatico=2)
pilote = Pilote(D=0.6, L=15)             # pila preexcavada de concreto, f'c = 21 MPa
r = capacidad_pilote(perfil, pilote)      # Meyerhof en la punta, alfa de la NSR-10 en la arcilla
print(r.resumen())
lat = analisis_lateral(pilote, H=30, nh=6250)   # k = nh z, cabeza libre
print(lat.resumen())
```

```
Punta en Arena densa, z = 15.00 m, sigma'_v = 150.5 kPa
Método de punta: Meyerhof (Nq* = 115, q'Nq* = 17,304, ql = 3,878)
qp = 3878.4 kPa, Qp = 1096.6 kN
...
 z sup  z inf  estrato          método                           f sup   f inf    Q [kN]
  0.00   2.00  Arcilla blanda   alfa NSR = 0.889                  22.2    22.2      83.7
  2.00   6.00  Arcilla blanda   alfa NSR = 0.889                  22.2    22.2     167.5
  6.00   9.00  Arena densa      K = 0.44, tan d = 2/3 tan phi     11.6    17.7      83.0
  9.00  15.00  Arena densa      K = 0.44, tan d = 2/3 tan phi     17.7    17.7     200.3
Qs = 534.5 kN
Qu = Qp + Qs = 1631.1 kN
Q_adm = Qp/3 + Qs/1.5 = 721.9 kN (FS global equivalente 2.26)
...
k = nh z con nh = 6250 kN/m3; T = (EI/nh)^(1/5) = 1.854 m; pilote largo (L/T = 8.1 >= 5)
Desplazamiento de la cabeza: 3.39 mm
Momento máximo: 42.9 kN·m a z = 2.45 m
```

Otras opciones: `metodo_punta="vesic"`, `metodo_arcilla="alfa_das"`, `"beta"` (con `phi_R`) o `"lambda"`, `K` y `relacion_delta` propios, `z_neutro` para la fricción negativa y `condicion="maxima"` o `"sismo"`. `asentamiento_pilote` da el asentamiento elástico y `punta_spt` y `friccion_spt` las correlaciones con el SPT.

### Grupos de pilotes

Capacidad de un grupo de 3 × 3 pilotes sobre el mismo perfil, con el dado y el pilote diseñados con la NSR-10:

```python
from geotecnia_nsr10.pilotes import (GrupoPilotes, Pilote, capacidad_grupo, cargas_por_pilote, disenar_dado,
                                     disenar_pilote)
from geotecnia_nsr10.superficiales import Cargas, Columna, Materiales

grupo = GrupoPilotes(Pilote(D=0.5, L=16, z_cabeza=1.5), n1=3, n2=3, s=1.5)
rg = capacidad_grupo(perfil, grupo)              # suma, bloque y eficiencia de Converse-Labarre
cargas = Cargas(PD=2000, PL=800)
dado = disenar_dado(grupo, Columna(0.5, 0.5), cargas, Materiales(fc=28))
filas = cargas_por_pilote(grupo, cargas, peso_dado=dado.peso)
pilote = disenar_pilote(grupo.pilote, filas)     # C.15.11: vaciado en sitio, DMO
print(rg.resumen(), dado.resumen(), pilote.resumen(), sep="\n\n")
```

```
Criterio                                                          Qu [kN]  Q_adm [kN]
Suma de los pilotes individuales                                  10621.0      4796.1
Bloque de suelo que envuelve los pilotes                          51416.9     18441.0
Eficiencia de grupo, Converse-Labarre (eta = 0.727)                7720.3      3486.2
Gobierna: Eficiencia de grupo, Converse-Labarre (eta = 0.727)
Q_adm del grupo = 3486.2 kN
Carga admisible por pilote = 387.4 kN
...
Dimensiones: 4.00 m (x) por 4.00 m (y), h = 0.75 m (d = 0.581 m; del centro del pilote al borde 0.50 m); peso propio 288.0 kN
Punzonamiento alrededor de la columna (b0 = 4.32 m): Vu = 3271.1 kN, phiVc = 3289.3 kN (0.99, 1.2D+1.6L)
Flexión, barras paralelas a x: Mu = 1533.3 kN·m, As = 7179 mm2 -> 37 barras #5 cada 11 cm (As = 7363 mm2)
...
C.15-2   D + L, máximo 0.25 f'c Ag: 343.1 kN <= 1030.8 kN -> cumple
Refuerzo longitudinal: 5 barras #5 (As = 995 mm2, cuantía 0.0051), separación libre 182 mm, longitud 8.00 m
Estribos #3: cada 75 mm en los 1.20 m superiores y cada 254 mm (16 db) en el resto de la zona armada
```

La carga del pilote más cargado (343 kN, con el peso del dado) es menor que la admisible por pilote dentro del grupo (387 kN). `cargas_en_pilotes` reparte cargas con momentos, y `asentamiento_grupo_vesic`, `asentamiento_grupo_meyerhof`, `asentamiento_grupo_cpt` y `consolidacion_grupo` dan el asentamiento del grupo.

### Interfaz web

```bash
streamlit run app.py
```

La app está organizada por módulos, como una suite de programas de geotecnia: el menú lateral agrupa **Cimentaciones** (zapatas aisladas, pilotes y grupos de pilotes), **Estructuras de contención** (muros y empujes), **Estabilidad** (taludes y licuación), **Ensayos de campo** (SPT y CPT) y **Ayuda**. La página de inicio muestra los módulos como una cuadrícula de tarjetas con buscador.

Todos los módulos usan el mismo marco de trabajo: a la derecha, el panel de **cuadros** en el orden del flujo (proyecto, configuración, suelos, agua, geometría, cargas, métodos y luego los resultados y la memoria); arriba, el dibujo del modelo, siempre visible; abajo, el cuadro activo. La configuración (condición de diseño, método, límites) se edita en una ventana aparte. Empujes, taludes y muros admiten **etapas** (por ejemplo, nivel freático, sobrecarga o sismo distintos), que se agregan o quitan con + y − y se comparan en los resultados.

- **Zapatas aisladas:** planta con el perímetro crítico de punzonamiento, chequeos, refuerzo, despiece con cantidades de obra y memoria de cálculo. La presión admisible se da directamente, se calcula con un suelo homogéneo o con un **perfil de suelo** editable (con nivel freático, columna estratigráfica, diagramas de esfuerzos y asentamientos).
- **Asentamientos:** cuadros de perfil (con E, Cc, Cr, e0, OCR y cv), agua, cimentación y carga; incremento de esfuerzo bajo el centro (Boussinesq y 2:1) frente a 0.1 σ'v, asentamiento inmediato de Schmertmann, consolidación por subcapas, curva de asentamiento en el tiempo y memoria de cálculo.
- **Muros de contención:** cuadros de geometría, material, relleno, fundación, sobrecarga y sismo; dibujo del muro con el diagrama de empuje, las fuerzas y la presión de contacto; chequeos de la NSR-10 en condición estática y sísmica, tabla de fuerzas, diseño del refuerzo y memoria.
- **Pilotes:** cuadros de perfil, agua, pilote, cargas, métodos y factores de seguridad; capacidad por punta y fricción con el dibujo del pilote en el perfil, la fricción unitaria y la resistencia acumulada; tabla de fricción por tramos y comparación de métodos (Meyerhof, Vesić, alfa, beta, lambda y SPT); asentamiento; carga lateral con las gráficas de desplazamiento, momento, cortante y reacción del suelo; memoria de cálculo.
- **Grupos de pilotes:** cuadros de perfil, agua, pilotes y grupo, cargas y columna, dado y pilote, métodos y factores de seguridad; criterios de capacidad de H.4.4.1 con la comparación de eficiencias; corte del grupo en el perfil con el reparto 2:1 y planta del dado con la carga de cada pilote; asentamiento elástico y por consolidación; diseño del dado (punzonamiento, cortante, flexión, despiece y cantidades) y del pilote (C.15.11); memoria de cálculo.
- **Empujes de tierras:** diagrama de presiones de Rankine sobre el perfil (suelo y agua) y calculadora de coeficientes de Rankine, Coulomb y Mononobe-Okabe.
- **Pantallas:** cuadros de geometría, suelo, agua y ancla; dibujo de la pantalla con el diagrama de presión neta; profundidad teórica y de diseño, fuerza en el ancla, momento máximo y memoria.
- **Taludes:** círculo crítico con Bishop simplificado, Spencer o Fellenius, FS de Bishop y Fellenius sobre el mismo círculo, y dibujo de estratos, nivel freático, dovelas y superficie de falla.
- **Ensayo SPT:** correcciones del número de golpes, correlaciones (φ, Dr, su, E) y gráficas con la profundidad.
- **Ensayo CPT:** registro de qc, fs y u2; perfiles de qt, Fr e Ic; tabla de clasificación por zonas SBTn y de parámetros (φ', Dr, E', su, OCR); licuación con Robertson y Wride.
- **Licuación:** registro de golpes con el contenido de finos, sismo (amax y Mw), tabla con CSR, CRR y FS por ensayo y gráfica del FS con la profundidad.

**Memoria de cálculo:** cada módulo con memoria (zapatas, pilotes, grupos, asentamientos, muros, licuación, SPT y CPT) la muestra en pantalla y la descarga en texto o en Word (hoja horizontal, con el nombre, el autor y la descripción del cuadro Proyecto).

**Ayuda en tres niveles:** el signo ? junto a cada dato explica qué es, en qué unidades va y qué valor es típico; el botón ? de cada cuadro abre una ventana con la teoría (ecuaciones, hipótesis y numerales de la NSR-10); y la página **Ayuda y teoría** reúne todos los temas en un árbol con buscador. Los textos están en `ayuda/`, un archivo Markdown por tema, para corregirlos sin tocar el código.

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
| CPT: qt = 10.1 MPa, fs = 50 kPa, σv = σ'v = 100 kPa | Qtn = 100, Fr = 0.5 %, Ic = 1.734 (zona 6), φ' = 39.6°, Dr = 53 %, E' = 64.5 MPa | Cálculo manual |
| CPTu: qc = 800, u2 = 300, a = 0.8, σv = 90, u0 = 49.05 kPa | qt = 860 kPa, su = 55.0 kPa, OCR = 6.2, Bq = 0.326 | Cálculo manual |
| Contacto parcial: P = 1000, B = L = 2, e = 0.5 / ex = ey = 0.6 | q_max = 666.7 kPa en el 75 % del área / 2343.75 kPa en el 32 % (pirámide en una esquina, q_max = 6P/(ab)); la solución numérica da lo mismo con error < 0.1 % | Cálculo a mano |
| Solicitaciones con presión trapezoidal: Pu = 1000, Mux = 200, zapata 2 × 2, columna 0.4, d = 0.4 | Vu punzonamiento 840 kN, cortante 296 kN, Mu en la cara 230.4 kN·m (256 con la presión máxima uniforme) | Cálculo a mano |
| Punzonamiento con momento (C.11.11.7): columna 0.4 × 0.4, d = 0.4, Vu = 840 kN, Mux = 200 kN·m | γv = 0.4, Jc = 0.1451 m⁴, vu = 656.25 + 220.59 = 876.84 kPa | Cálculo a mano |
| Licuación con el CPT | Kc(2.0) = 1.300; CRR7.5 = 0.173 con Qtn,cs = 100 y 0.0833 con 40; CSR = 0.2343 a 6 m con NF a 2 m y amax = 0.25 g | Cálculo manual |
| Licuación: z = 6 m, NF a 2 m, N = 12, FC = 15 %, amax = 0.25 g, Mw = 7.5 | CSR = 0.2364, (N1)60cs = 16.32, CRR7.5 = 0.1736, FS = 0.734 (1.059 con Mw = 6.5) | Cálculo manual |
| Factor de influencia bajo la esquina, m = n = 1 / m = 2, n = 1 / m = n = 0.5 | 0.1752 / 0.1999 / 0.0840 | Tabla de Newmark |
| Schmertmann: zapata 2×2, Df = 1, q = 200 kPa, E = 20 MPa | Se = 12.97 mm | Cálculo manual (área del diagrama Iz) |
| Consolidación NC: H = 4 m, Cc = 0.3, e0 = 0.9, σ'0 = 60, Δσ = 40 kPa | S = 140.1 mm (OC con σ'p = 80: 74.4 mm) | Cálculo manual |
| Factor tiempo para U = 50 % y 90 % | Tv = 0.197 y 0.848 | Valores clásicos de Terzaghi |
| Arcilla de 4 m, cv = 1.5 m²/año, t = 0.525 años | Drenaje doble: U = 50 %; drenaje simple: U = 25.0 % | Cálculo a mano con Tv(U) |
| Empuje activo, arena φ = 30°, H = 6 m (seca / NF a 3 m) | 108 kN/m a 2.00 m / 140.43 kN/m a 1.77 m | Cálculo manual |
| Empuje activo, arcilla c = 10 kPa, H = 6 m | 215.11 kN/m (zona de tracción z0 = 1.11 m) | Cálculo manual |
| Coulomb φ = 30°, δ = 20° / Mononobe-Okabe φ = 30°, kh = 0.2 | Ka = 0.2973 / KAE = 0.4733 | Cálculo manual |
| Talud en arcilla φ = 0, círculo crítico, β = 90° / 60° | m = c/(F γ H) = 0.261 / 0.191 (diferencia < 1 %) | Número de estabilidad de Taylor (1937) |
| Talud en arena seca φ = 30°, β = 26.57° | FS = 1.1545 (talud infinito: 1.1547) | tan φ / tan β |
| Círculo fijo con φ = 0 | FS de las dovelas = FS exacto por integración del área | Integración independiente |
| Muro en voladizo con relleno inclinado 10° (Ka = 0.3532 del libro) | ΣV = 470.7 kN/m, ΣMR = 1130.0 kN·m/m, FS volcamiento 2.95, deslizamiento con pasivo 2.70, e = 0.411 m, FS capacidad portante 2.98 | Das, *Principles of Foundation Engineering* (SI), ejemplo 8.1 |
| Muro de gravedad con Coulomb (θ = 15°, δ = 2φ/3) | Ka = 0.4023, ΣV = 360.8 kN/m, FS volcamiento 2.67, deslizamiento 1.37 sin pasivo y 2.84 con pasivo, e = 0.483 m | Das, ejemplo 8.2 |
| Pantalla de 4 m, relleno horizontal φ = 30° | Mu = 1.6 × 64 kN·m/m, Vu = 1.6 × 48 kN/m | Cálculo manual |
| Mononobe-Okabe en el trasdós virtual, φ = 30°, kh = 0.15 | KAE = 0.4329, incremento a 0.6H | Cálculo manual |
| Spencer en un talud c-φ seco | Con θ = 0 el FS de momentos es igual al de Bishop; en la solución ΣQ = 0 y ΣQ cos(α − θ) = 0 | Demostración algebraica y cálculo |
| Das 9.1, tablestaca en voladizo en arena | L4 = 4.75 m (el libro escribe ≈ 4.8, su cuártica da 4.747), Mmax = 209.4 kN·m/m, S = 1.217e-3 m³/m | Das, ejemplo 9.1 |
| Das 9.5, tablestaca anclada (soporte libre) | L4 = 2.682 m (libro 2.7), F = 116.1 kN/m y Mmax = 352.0 kN·m/m con ese L4 (libro 115 y 344.9 con L4 = 2.7) | Das, ejemplo 9.5 |
| Método de resortes, 3 pilotes, H = 0, cabezas articuladas | N_i = V/n + M x_i/Σx² exacto; con kv → ∞ cada pilote es uno de cabeza empotrada con H/n | Solución cerrada del dado rígido y `analisis_lateral` |
| Sobrecarga en franja: a' = 2, b' = 1, q = 40 kPa, H = 6 m | P = 45.61 kN/m a 3.96 m de la base (el libro da 45.63 con los ángulos redondeados) | Das, ejemplos 7.8 y 7.9 |
| Perfil de diseño desde el SPT | φ promedio en la arena y c = su de Stroud en la arcilla | Cálculo manual |
| Zapata de 1.36 × 1.36 m, φ' = 34°, Df = 1.22 m, NF a 0.61 m, FS = 3 | q = 15.40 kPa, Fqd = 1.235, Qall = 667.2 kN (el libro escribe Fqd = 1 + 1.05/B, que sale de Df en pies, y redondea B a 1.3 m) | Das, ejemplo 3.3 (edición SI) |
| Zapata cuadrada de 4 × 4 m, D = 1125, L = 675 kN, columna 0.5 m, h = 0.75 m | Vu = 661.3 y 2225.2 kN, φVc = 1534.2 y 3462 kN, Mu = 930.27 kN·m, As = 3800 mm²; As mínimo con b·h (el libro usa b·d) | Das, apéndice A.5 (edición de 2016) |
| Zapata rectangular de 1.5 × 3 m, D = 290, L = 110 kN, columna 0.4 m | Vu = 163.13 y 455.66 kN, φVc = 318.3 y 1262.25 kN, Mu = 147.59 y 52.83 kN·m, banda central 2/3 | Das, apéndice A.6 (edición de 2016) |
| Pilote de 0.45 × 0.45 m en arena φ = 35°, L = 15 m: punta de Meyerhof | Qp = 1014 kN (limitada por ql) | Das, ejemplo 11.1 |
| El mismo pilote con Vesić (Es = 250 pa) | Ir = 56, Irr = 41.3, Qp = 1738 kN (el libro usa un σ'o que no sale de su fórmula y da 1559 kN) | Das, ejemplo 11.1 |
| Tubo de 406 mm en arcilla, cu = 100 kPa en la punta | Qp = 116.5 kN (Meyerhof), 149.0 kN (Vesić, Irr = 300) | Das, ejemplo 11.2 |
| SPT: N60 = 24 en la punta, N60 = 15 en el fuste | Qp = 893 y 575 kN; Qs = 556 y 911 kN (Meyerhof y Briaud) | Das, ejemplos 11.3 y 11.4 |
| Fricción en arena con K = 1.3, δ' = 0.8φ' y L' = 15D | Qs = 1659 kN | Das, ejemplo 11.5 |
| Fricción en arcilla de tres estratos, L = 30 m | alfa 1538 kN, lambda 1727 kN, beta 2670 kN | Das, ejemplo 11.7 |
| Fricción en arena con NF, tan δ' = 2/3 tan φ' (NSR-10) y adhesión 2/3 c' | Igual a la integración manual del diagrama de σ'v | Cálculo manual |
| Asentamiento de un pilote octogonal de 21 m | se1 = 3.53 mm, se2 = 15.5 mm, se3 = 0.84 mm | Das, ejemplo 11.10 |
| Perfil HP de 25 m en arena, nh = 12 000 kN/m³ | T = 1.16 m, 8 mm en la cabeza con 53.6 kN, Mmax = 0.772 Qg T | Das, ejemplo 11.11 (Matlock y Reese) |
| Viga semi-infinita sobre resortes, cabeza libre y empotrada | y0 = 2Hβ/k y Hβ/k, Mmax = 0.3224 H/β, M0 = H/2β | Solución exacta (Hetényi) |
| Pilote casi rígido con k constante | y0 = 4H/(kL), giro −6H/(kL²) | Equilibrio de cuerpo rígido |
| Grupo de 3 × 4 pilotes de 356 mm en dos arcillas, s = 889 mm, L = 18.29 m | Suma de los pilotes 14 297 kN (el libro toma α = 0.51 en vez del 0.525 de su tabla y da 14 011 kN); bloque 19 208 kN con Nc* = 8.73 de la figura digitalizada (19 217 kN con el 8.75 que lee el libro); gobierna la suma | Das, ejemplo 11.18 |
| Asentamiento elástico del grupo, Bg = 7D | sg = √7 se = 52.09 mm con el se del libro (19.69 mm) y 52.44 mm con el se corregido (19.82 mm) | Das, ejemplo 11.19 |
| Consolidación de un grupo en tres arcillas, carga a 2L/3 con reparto 2:1 | 162.4 + 15.7 + 5.4 = 183.5 mm | Das, ejemplo 11.20 |
| Eficiencias de un grupo de 3 × 3, D = 0.4 m, s = 1.2 m | Converse-Labarre 0.727, Los Angeles 0.792, Seiler y Keeney 0.709, bloque 0.990 | Das, Tabla 11.17, cálculo manual |
| Dado rígido de 3 × 2 pilotes, s = 1.5 m, P = 1800 kN, Mx = 270 y My = 135 kN·m | Carga máxima 375 kN y mínima 225 kN | Cálculo manual |
| Dado de 2 × 2 pilotes de 0.5 m, s = 1.5 m, PD = 1200, PL = 600 kN, f'c = 28 MPa | B = L = 2.50 m, h = 0.65 m (con 0.60 m falla el punzonamiento), Mu = 600 kN·m por dirección | Cálculo manual |
| Pilote vaciado en sitio de 0.5 m, L = 15 m, DMO | 5 barras #5, refuerzo en 7.50 m, estribos #3 cada 75 mm en los 1.20 m superiores | NSR-10 Tabla C.15.11-1 |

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
    cpt.py               CPT: normalización, Ic, zonas SBTn y correlaciones (Robertson)
  licuacion/
    spt.py               potencial de licuación con el SPT (Youd et al., 2001)
    cpt.py               potencial de licuación con el CPT (Robertson y Wride, 1998)
  asentamientos/
    esfuerzos.py         incremento de esfuerzo (Boussinesq y 2:1)
    inmediato.py         Schmertmann
    consolidacion.py     consolidación primaria y tiempo
  empujes/
    coeficientes.py      K0, Rankine, Coulomb, Mononobe-Okabe
    presiones.py         diagrama de presión lateral y empuje sobre el perfil
    franja.py            empuje de una sobrecarga en franja (elasticidad, Jarquio)
  pantallas/
    tablestacas.py       tablestacas en arena: voladizo y anclada (soporte libre)
  taludes/
    circular.py          dovelas, Fellenius, Bishop, Spencer y búsqueda del círculo crítico
  muros/
    geometria.py         muros en voladizo y de gravedad: secciones, áreas y centroides
    estabilidad.py       empujes, fuerzas, volcamiento, deslizamiento y capacidad portante
    diseno.py            refuerzo de la pantalla, la puntera y el talón
  pilotes/
    geometria.py         sección, tipo de pilote y módulo de elasticidad
    capacidad.py         punta, fricción por tramos, fricción negativa y FS de la NSR-10
    asentamiento.py      asentamiento elástico de Vesić
    lateral.py           carga lateral: viga sobre resortes de Winkler por elementos finitos
    grupo.py             grupos: eficiencia, bloque, capacidad (H.4.4.1), reparto y asentamiento
    resortes.py          grupo por el método de resortes: dado rígido sobre vigas de Winkler
    dado.py              diseño del dado sobre pilotes y diseño estructural del pilote (C.15)
  superficiales/         cimentaciones superficiales
    capacidad.py         capacidad portante (también con carga inclinada)
    dimensionamiento.py  dimensiones en planta y presiones de contacto
    diseno.py            flujo completo de la zapata y memoria de cálculo
  estructural/           concreto reforzado, común a zapatas, muros y dados
    concreto.py          punzonamiento, cortante, flexión, acero mínimo
    barras.py            barras #4 a #8, masa por metro y selección de separación
    despiece.py          anclaje, cartilla de hierros y cantidades de obra
tests/                   pruebas con pytest
ejemplos/                scripts de ejemplo
app.py                   interfaz en Streamlit: menú de módulos
paginas/                 una página por módulo (inicio, zapatas, pilotes, grupo_pilotes, asentamientos,
                         muros, empujes, taludes, licuacion, spt, ayuda)
ayuda/                   textos de la ayuda, un archivo Markdown por tema
ayuda_app.py             botón ? y ventana de ayuda, árbol de temas y buscador
utilidades_app.py        tabla de estratos, colores y tablas de resultados comunes a las páginas
```

## Supuestos y limitaciones

- Zapata aislada rectangular, columna rectangular centrada, concreto de peso normal.
- Carga sin inclinación en la capacidad portante. Con `ParametrosSuelo` se supone suelo homogéneo y nivel freático profundo; con `PerfilSuelo` se tienen en cuenta el nivel freático y el estrato de apoyo, pero si hay un cambio de estrato entre Df y Df + B solo se emite un aviso (no se aplica Meyerhof y Hanna).
- Con momentos, por defecto la resultante debe quedar dentro del núcleo central (q_min ≥ 0). Con `Opciones(contacto_min=0.75)` (Configuración en la app) se acepta el contacto parcial si queda en contacto al menos esa fracción del área; el porcentaje es un criterio del diseñador. El cortante, el punzonamiento y la flexión se calculan integrando la distribución real de presiones últimas (trapezoidal, o triangular con contacto parcial) de cada combinación. El punzonamiento con momentos suma el esfuerzo por la transferencia del momento de la columna por excentricidad del cortante (C.11.11.7), con el momento completo de la columna.
- `d` es el promedio de las dos capas de refuerzo.
- El diseño completo es para columna centrada (interna). El punzonamiento para columnas de borde y esquineras ya está disponible en `concreto.punzonamiento(..., posicion=...)`, sin la transferencia de momento por excentricidad del cortante (C.11.11.7); se integrará con las zapatas medianeras.
- Los asentamientos solo se calculan con `perfil=`: inmediato si los estratos de la zona de influencia tienen `E`, y por consolidación si hay estratos con `Cc`. Se usa la presión de servicio q = P/(B·L) + γ_prom·Df y se verifican contra `Opciones(asentamiento_max=...)` si se da. No hay asentamiento diferencial entre zapatas.
- **Todavía no se verifican** la transferencia de fuerzas en la base de la columna (C.15.8) ni las solicitaciones sísmicas o de vigas de amarre.
- **Muros:** relleno drenado (sin presión de agua, H.6.5 pide drenes y filtros), estratos horizontales bajo la base y empuje activo. El deslizamiento se verifica sin el empuje pasivo (H.6.7 b); el FS con pasivo solo se informa. La sobrecarga sobre el talón no se cuenta como estabilizante. En el muro de gravedad no se cuenta el suelo sobre la cara trasera. La estabilidad general del conjunto muro-terreno se revisa aparte, con el módulo de taludes. El diseño estructural da el refuerzo principal, pero todavía no las longitudes de desarrollo, los traslapos ni el despiece del muro.
- **Pilotes:** capacidad a compresión; no se calcula la capacidad a tracción (H.4.4.1 la descarta si el pilote no se diseñó para ello). El plano neutro de la fricción negativa lo da el usuario, y en ese tramo se usa la misma fricción unitaria del fuste. En el asentamiento la carga se reparte entre punta y fuste en proporción a Qp y Qs (conservador para la punta). La carga lateral usa resortes lineales: con cargas grandes el suelo cerca de la superficie plastifica y el desplazamiento real es mayor.
- **Grupos de pilotes:** grupos rectangulares de n1 × n2 pilotes iguales, con la misma separación en las dos direcciones, y dado rígido; el diseño estructural del pilote, y por eso la página, es solo para pilotes de concreto. La eficiencia se aplica al grupo completo, no a subgrupos. La carga de arrastre del grupo es n Qn (conservador). En suelos con fricción el bloque usa la fricción unitaria y la qp del pilote. El asentamiento elástico es el mayor de los métodos calculados y se suma al de consolidación. El dado se diseña con C.11.11 y C.15.5.4 (no con el modelo puntal-tensor del Apéndice C-A), con reacciones mayoradas solo de las cargas de la columna; no se revisan el punzonamiento combinado de dos pilotes cercanos ni la transferencia en la base de la columna (C.15.8). Del pilote se revisan los esfuerzos axiales y el refuerzo mínimo de C.15.11; la flexión por carga lateral (C.15.11.4) se diseña aparte.
- **Licuación:** método simplificado con el SPT o el CPT para terreno plano (sin Kα); no calcula el asentamiento ni el corrimiento lateral después de la licuación, y no evalúa los suelos finos cohesivos, que la NSR-10 pide revisar con IP, wn y LL.

Esta herramienta es de apoyo académico y profesional. Los resultados deben ser revisados por un ingeniero responsable.

## Hoja de ruta

- [x] Longitud de desarrollo y ganchos
- [x] Despiece y cantidades de obra
- [x] Punzonamiento para columnas de borde y esquineras
- [ ] Modo revisión (verificar dimensiones dadas)
- [x] Presión con excentricidad grande (contacto parcial)
- [ ] Cuadro de varias zapatas de un proyecto
- [ ] Unidades tonf y kgf/cm²
- [ ] Aplastamiento en la base de la columna
- [x] Asentamientos elásticos (Schmertmann) y por consolidación, con tiempo
- [x] Asentamientos dentro del diseño de la zapata y en la app
- [ ] Presión trapezoidal real en el diseño a flexión y cortante
- [ ] Exportar la memoria de cálculo a PDF y la cartilla de hierros a Excel
- [ ] Zapatas medianeras y combinadas
- [x] Muros de contención en voladizo y de gravedad: estabilidad, sismo y diseño del refuerzo
- [ ] Muros: longitudes de desarrollo, traslapos, despiece y cantidades de obra
- [x] App organizada por módulos, con ayuda en tres niveles (dato, cuadro y página con buscador)
- [x] Página de asentamientos en la app

Módulos geotécnicos planeados, en orden:

- [x] Perfil de suelo común (estratos, nivel freático, esfuerzos efectivos)
- [x] Usar el perfil de suelo en la capacidad portante (nivel freático y estrato de apoyo)
- [ ] Capacidad portante en suelos estratificados (Meyerhof y Hanna)
- [x] Perfil de suelo en la app
- [x] Ensayos de campo: correcciones y correlaciones de SPT
- [x] Ensayos de campo: CPT (Robertson)
- [x] Empujes de tierra (Rankine, Coulomb, Mononobe-Okabe)
- [x] Estabilidad de taludes (Fellenius, Bishop simplificado, círculo crítico)
- [x] Taludes en la app (círculo crítico dibujado)
- [x] Muros de contención (usa empujes, capacidad portante y concreto reforzado)
- [ ] Taludes: nivel freático inclinado, sobrecargas y sismo pseudoestático
- [x] Capacidad de pilotes: punta, fricción, fricción negativa, asentamiento y carga lateral
- [x] Grupos de pilotes: eficiencia, falla en bloque, reparto de cargas en el dado y asentamiento del grupo
- [x] Diseño estructural del pilote y del dado
- [ ] Pilotes: curvas p-y no lineales, capacidad a tracción, flexocompresión del pilote y dado con puntal-tensor
- [x] Potencial de licuación con el SPT (Youd et al., 2001; NSR-10 H.7.4)
- [x] Licuación con el CPT (Robertson y Wride, 1998)
- [ ] Licuación: asentamiento y corrimiento lateral después de la licuación

## Licencia

MIT
