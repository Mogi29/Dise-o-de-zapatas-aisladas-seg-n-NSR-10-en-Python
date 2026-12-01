# Contexto del proyecto: geotecnia-nsr10

Librería en Python para el diseño geotécnico según la **NSR-10**, organizada por módulos que comparten la misma descripción del suelo, con interfaz web en Streamlit. Es un proyecto de portafolio en GitHub.

- Repositorio: https://github.com/Mogi29/geotecnia-nsr10 (público, rama `main`). Antes se llamaba `Dise-o-de-zapatas-aisladas-seg-n-NSR-10-en-Python`; GitHub redirige la URL vieja.
- Paquete instalable: `geotecnia-nsr10` (versión 0.1.0), módulo de Python `geotecnia_nsr10`.
- Las preferencias personales del usuario están en `CLAUDE.local.md` (no se sube a GitHub).

## Cómo trabajar

```bash
pip install -e ".[app,dev]"    # instalación en modo editable
pytest -v                      # 58 pruebas, todas deben pasar
streamlit run app.py           # interfaz web en http://localhost:8501
python ejemplos/ejemplo_basico.py
python ejemplos/ejemplo_perfil.py
```

- Cada mejora va en **su propio commit**, con un mensaje descriptivo en español, para que el historial muestre el avance.
- Toda función nueva de cálculo lleva pruebas en `tests/`, comparadas contra un valor calculado a mano o tomado de un libro. La fuente va en el comentario de la prueba. No citar números de tabla, ejemplo o página de un libro que no se haya consultado.
- Al terminar un cambio: actualizar el README (tabla "Qué hace", tabla de validación, supuestos, hoja de ruta) si corresponde.
- Comentarios, nombres de variables y documentación en español. Cada chequeo cita su numeral de la NSR-10.
- Para mover archivos usar `git mv`, para conservar el historial.
- Para revisar la app sin navegador: `streamlit.testing.v1.AppTest.from_file("app.py")`.

## Estructura

```
geotecnia_nsr10/
  suelo/
    perfil.py            Estrato, PerfilSuelo: estratos, nivel freático, sigma, u, sigma' (Terzaghi)
  superficiales/
    capacidad.py         Meyerhof (forma De Beer, profundidad Hansen, Ngamma de Vesić);
                         capacidad_portante (suelo homogéneo) y capacidad_portante_perfil (con NF)
    dimensionamiento.py  B x L con cargas de servicio, q_ef = q_adm - gamma_prom*Df, presiones trapezoidales
    diseno.py            orquestador: Cargas, Columna, Materiales, Opciones -> ResultadoZapata
  estructural/           concreto reforzado, reutilizable en muros y dados de pilotes
    concreto.py          punzonamiento (interna/borde/esquinera), cortante en una dirección,
                         flexión (Whitney, et >= 0.005), acero mínimo, banda central
    barras.py            barras #4 a #8 (diámetro, área, masa kg/m), selección de barra y separación
    despiece.py          longitud de desarrollo recta y con gancho, cartilla de hierros, cantidades
tests/                   test_perfil, test_capacidad, test_capacidad_perfil, test_concreto,
                         test_despiece, test_diseno
ejemplos/                ejemplo_basico.py (q_adm dada y suelo homogéneo), ejemplo_perfil.py (perfil y zapata con NF)
app.py                   interfaz Streamlit
```

Cada módulo geotécnico nuevo va en su propio subpaquete (`asentamientos/`, `empujes/`, `muros/`, `taludes/`, `pilotes/`, `licuacion/`, `ensayos/`) y recibe un `PerfilSuelo`.

## Convenciones

- **Unidades:** longitudes en m, fuerzas en kN, momentos en kN·m, presiones y esfuerzos en kPa, pesos unitarios en kN/m³, ángulos en grados, resistencias de materiales (f'c, fy) en MPa, áreas de acero en mm². Conversión clave: `sqrt(f'c [MPa]) * 1000` da kPa. γw = 9.81 kN/m³ (`GAMMA_W`).
- **Profundidades:** z desde la superficie hacia abajo. El nivel freático es una profundidad; `None` significa profundo.
- **Ejes:** B es el lado de la zapata en x y L el lado en y. La columna mide c1 en x y c2 en y. `Mx` produce excentricidad en x (ex = Mx/P) y `My` en y.
- **Peralte efectivo:** d = h − recubrimiento − db (promedio de las dos capas). Recubrimiento de 7.5 cm (C.7.7.1).
- **Barras:** designación colombiana en octavos de pulgada (#4 = 1/2", #5 = 5/8", ...).

## Flujo de `disenar_zapata`

Recibe exactamente una de tres fuentes de capacidad: `q_adm`, `suelo=ParametrosSuelo(c, phi, gamma, FS)` o `perfil=PerfilSuelo(...)` con `FS`.

1. Dimensiona B × L con cargas de servicio (D + L), en pasos de 5 cm. Con `suelo` o `perfil` recalcula la capacidad en cada iteración. Exige q_max ≤ q_ef y q_min ≥ 0.
2. Calcula la presión última con 1.4D y 1.2D + 1.6L (B.2.4) y toma la mayor.
3. Busca la h mínima (desde 0.30 m, en pasos de 5 cm) que cumple d ≥ 15 cm, punzonamiento (C.11.11.2.1), cortante en una dirección (C.11.2.1.1) y flexión controlada por tracción. Si la barra elegida es mayor que la supuesta (#5), recalcula d.
4. Selecciona barras: As ≥ As_req y As_min = 0.0018·b·h, s ≤ min(3h, 45 cm), con separación práctica mínima de 10 cm.
5. Si la zapata es rectangular, reparte el acero de la luz corta en banda central con fracción 2/(β+1) (C.15.4.4.2).
6. Despiece: anclaje recto si ld cabe desde la cara de la columna; si no, gancho a 90° (ldh, extensión 12db); si tampoco cabe, "insuficiente". Calcula longitudes, pesos, kg de acero, m³ de concreto y cuantía.

`ResultadoZapata.resumen()` genera la memoria de cálculo (con capacidad portante y caso de NF si aplica), `.tabla_despiece()` la cartilla de hierros y `.geotecnia` el diccionario de capacidad. `.cumple` incluye los chequeos de concreto y los de anclaje.

## Decisiones técnicas tomadas

- **Norma:** NSR-10 Título C (equivalente en estos chequeos a ACI 318-08). El Título H se usará para licuación y taludes.
- **Nivel freático en la capacidad portante:** q = σ'(Df) y γ_eq = [σ'(Df + B) − σ'(Df)] / B. Esto reproduce exactamente los casos I, II y III de Das y funciona con varios estratos. c y φ son los del estrato de apoyo; si hay un cambio de estrato entre Df y Df + B solo se emite un aviso (Meyerhof y Hanna está pendiente). El perfil debe llegar al menos hasta Df + B, si no se lanza `ValueError`.
- **Con momentos**, el diseño estructural usa la presión última máxima como si fuera uniforme. Es conservador y está documentado como limitación.
- **Posición de la columna:** en una zapata aislada centrada la columna siempre es interna (αs = 40). `concreto.punzonamiento(..., posicion="borde"|"esquinera")` ya calcula el perímetro de 3 o 2 lados con αs de 30 o 20, pero el diseño completo no lo usa todavía. Queda listo para las zapatas medianeras. No incluye la transferencia de momento por excentricidad del cortante (C.11.11.7).
- **Proyecto de referencia:** se revisó `santiagovasquez1/DisenioZapatasWeb` (Angular, 2020, **sin licencia**: no copiar código) solo para sacar ideas de funciones. Errores que no hay que repetir: un factor fijo de 1.4 sobre la presión de servicio y calcular d sin descontar el diámetro de la barra.
- **Inspiración de alcance:** GEO5 (programas separados que comparten el suelo). Nombre, interfaz y textos propios; sus manuales de verificación solo sirven para comparar resultados.

## Valores de validación (verificados a mano)

| Caso | Resultado |
|---|---|
| Nc, Nq, Nγ con φ = 30° | 30.14 / 18.40 / 22.40 |
| Arcilla, c = 50 kPa, B = 2 m, Df = 1 m | qu = 386.4 kPa |
| Punzonamiento: qu = 300 kPa, zapata de 2×2, columna de 40×40, d = 0.40, f'c = 21 | b0 = 3.2 m, Vc = 1935.7 kN, φVc = 1451.8 kN |
| Flexión: Mu = 200 kN·m, b = 1 m, d = 0.50 | As = 1086 mm² |
| P = 1000 kN, q_adm = 250 kPa, Df = 1.5 | B = 2.15 m |
| ld de una #4, f'c = 21, fy = 420 | ld = 554 mm, ldh = 279 mm |
| Ejemplo base: PD = 600, PL = 300, columna de 40×40, q_adm = 250 | B = L = 2.05 m, h = 0.45 m, 13 #4 cada 16 cm por dirección, 49.1 kg de acero, 1.89 m³ de concreto |
| Perfil: 3 m de γ = 16.5, 4 m de γsat = 19.25, 5 m de γsat = 18, NF a 3 m; a 12 m | σ = 216.5, u = 88.29, σ' = 128.21 kPa |
| Arena φ = 30°, γ = 18, γsat = 20, zapata 2×2, Df = 1: NF profundo / a 2 m / a 0.5 m | qu = 839.8 / 787.3 / 605.1 kPa |
| Relleno 1 m (γ = 17) sobre arcilla c = 50 bajo el NF, zapata 2×2, Df = 1 | qu = 385.4 kPa |

**Pendiente de validar contra un ejemplo resuelto de un libro** (Das, *Principios de ingeniería de cimentaciones*): todavía no hay copia del libro en `../libros`.

## Libros disponibles en `../libros`

Fluent Python (Ramalho), Numerical Methods in Engineering with Python 3 (Kiusalaas), Python for Data Analysis (McKinney), Reliability-Based Design in Geotechnical Engineering (Phoon), NSR-10. El archivo de Fenton y Griffiths **no es el libro** (son 5 páginas de un boletín de la Vancouver Geotechnical Society). El libro completo solo está en préstamo en Internet Archive (no descargable).

## Historial de commits

1. Versión inicial: diseño de zapatas aisladas según NSR-10
2. README: URL real del repositorio
3. Punzonamiento según posición de la columna (interna, borde, esquinera)
4. Despiece del refuerzo, anclaje y cantidades de obra
5. App: leyenda fuera de la planta y decimales legibles en las tablas
6. Renombrar el proyecto a geotecnia-nsr10
7. Reorganizar el código en el paquete geotecnia_nsr10 por módulos
8. Módulo de perfil de suelo: estratos, nivel freático y esfuerzos in situ
9. Capacidad portante con perfil de suelo y nivel freático
10. App: perfil de suelo con nivel freático
11. CLAUDE.md del proyecto

## Pendientes, en orden sugerido

1. **Validar contra un ejercicio resuelto** (Das, McCormac, Nilson) o una zapata real del usuario. Agregarlo como prueba y como fila en la tabla de validación del README.
2. **Ensayos de campo (`ensayos/`):** correcciones de SPT (N60, (N1)60) y correlaciones con φ, Dr y módulo; CPT (Robertson).
3. **Asentamientos (`asentamientos/`):** inmediatos (Schmertmann), consolidación primaria y secundaria, consolidación en el tiempo. Completa el diseño de zapatas.
4. **GitHub Actions:** correr `pytest` en cada push y poner la insignia en el README.
5. **Demo en Streamlit Community Cloud** (share.streamlit.io). El usuario conecta su cuenta.
6. **Modo revisión:** el usuario ingresa B, L, h y el refuerzo, y la herramienta solo verifica.
7. **Empujes y muros (`empujes/`, `muros/`):** Rankine, Coulomb, Mononobe-Okabe; muros de gravedad y en voladizo (usa `estructural/`).
8. **Taludes (`taludes/`):** Fellenius, Bishop simplificado, búsqueda del círculo crítico; luego probabilidad de falla (Phoon).
9. **Pilotes** y **licuación** (Idriss y Boulanger, NSR-10 Título H).
10. Capacidad portante en suelos estratificados (Meyerhof y Hanna).
11. Excentricidad grande (e > B/6, contacto parcial: q_max = 2P / (3·L·(B/2 − e))).
12. Cuadro de varias zapatas con exportación a Excel; unidades tonf y kgf/cm²; transferencia de fuerzas en la base de la columna (C.15.8); presión trapezoidal real en el diseño; zapatas medianeras y combinadas.

## Ruta de aprendizaje acordada

El foco principal es la **geotecnia**, que el usuario domina. La parte estructural (concreto, muros, pórticos) acompaña. Se descartó por ahora *Functional Programming in Scala*: las ideas de funciones puras se aplican en Python.

Zapatas → perfil de suelo → ensayos y asentamientos → empujes y muros → taludes → pilotes y licuación → confiabilidad (Monte Carlo, Phoon). En paralelo, si hay tiempo: viga sobre fundación elástica (Winkler) y análisis matricial de pórticos 2D con resortes de suelo.
