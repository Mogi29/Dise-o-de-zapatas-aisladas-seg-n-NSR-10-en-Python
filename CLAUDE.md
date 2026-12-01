# Contexto del proyecto: geotecnia-nsr10

Librería en Python para el diseño geotécnico según la **NSR-10**, organizada por módulos que comparten la misma descripción del suelo, con interfaz web en Streamlit. Es un proyecto de portafolio en GitHub.

- Repositorio: https://github.com/Mogi29/geotecnia-nsr10 (público, rama `main`). Antes se llamaba `Dise-o-de-zapatas-aisladas-seg-n-NSR-10-en-Python`; GitHub redirige la URL vieja.
- Paquete instalable: `geotecnia-nsr10` (versión 0.1.0), módulo de Python `geotecnia_nsr10`.
- Las preferencias personales del usuario están en `CLAUDE.local.md` (no se sube a GitHub).

## Cómo trabajar

```bash
pip install -e ".[app,dev]"    # instalación en modo editable
pytest -v                      # 108 pruebas (unos 12 s; las de taludes son las lentas)
streamlit run app.py           # interfaz web en http://localhost:8501
python ejemplos/ejemplo_basico.py
python ejemplos/ejemplo_perfil.py
```

- Cada mejora va en **su propio commit**, con un mensaje descriptivo en español, para que el historial muestre el avance.
- Toda función nueva de cálculo lleva pruebas en `tests/`, comparadas contra un valor calculado a mano o tomado de un libro. La fuente va en el comentario de la prueba. No citar números de tabla, ejemplo o página de un libro que no se haya consultado.
- Al terminar un cambio: actualizar el README (tabla "Qué hace", tabla de validación, supuestos, hoja de ruta) si corresponde.
- Comentarios, nombres de variables y documentación en español. Cada chequeo cita su numeral de la NSR-10.
- Para mover archivos usar `git mv`, para conservar el historial.
- Para revisar la app sin navegador: `streamlit.testing.v1.AppTest.from_file("app.py")`. Si la app ya está corriendo y se cambió la librería, hay que reiniciar Streamlit (solo recarga `app.py`).
- **Integración continua:** `.github/workflows/pruebas.yml` corre `pytest` con Python 3.10 y 3.13 en cada push (insignia en el README). Python 3.9 ya no existe en los servidores de GitHub; por eso `requires-python = ">=3.10"`. Estado de la última corrida: `https://api.github.com/repos/Mogi29/geotecnia-nsr10/actions/runs?per_page=1`.

## Estructura

```
geotecnia_nsr10/
  suelo/
    perfil.py            Estrato (c, phi, E, Cc, Cr, e0, ocr, cv), PerfilSuelo: nivel freático, sigma, u, sigma'
  ensayos/
    spt.py               N60 (Skempton), (N1)60 con CN de Liao y Whitman <= 1.7, phi (Hatanaka y Uchida),
                         Dr (Skempton), su (Stroud), Es (Kulhawy y Mayne); SondeoSPT sobre un perfil
  asentamientos/
    esfuerzos.py         Boussinesq integrado (Newmark) en cualquier punto por superposición; método 2:1
    inmediato.py         Schmertmann (1978): C1, C2, diagrama Iz interpolado entre L/B = 1 y 10
    consolidacion.py     consolidación primaria NC/OC por subcapas; Tv(U), U(Tv), tiempo
  empujes/
    coeficientes.py      K0 (Jaky, OCR), Rankine (relleno inclinado), Coulomb, Mononobe-Okabe
    presiones.py         diagrama de Rankine sobre el perfil (c sin tracción, NF, sobrecarga), empuje y brazo
  taludes/
    circular.py          Talud, Circulo, dovelas, Fellenius, Bishop, buscar_circulo_critico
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
tests/                   test_perfil, test_capacidad, test_capacidad_perfil, test_concreto, test_despiece,
                         test_diseno, test_spt, test_asentamientos, test_empujes, test_taludes
ejemplos/                ejemplo_basico.py (q_adm dada y suelo homogéneo), ejemplo_perfil.py (perfil y zapata con NF)
app.py                   interfaz Streamlit (zapatas; modo perfil con tabla de estratos y asentamientos)
pages/2_Taludes.py       página de taludes: búsqueda del círculo crítico (cacheada) y dibujo
utilidades_app.py        COLUMNAS, estratos_desde_tabla, COLORES_ESTRATOS (comunes a las páginas)
.github/workflows/       pruebas.yml (CI)
```

Cada módulo geotécnico nuevo va en su propio subpaquete (`muros/`, `pilotes/`, `licuacion/`) y recibe un `PerfilSuelo`.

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
7. Solo con `perfil`: asentamiento inmediato (Schmertmann, si hay `E` en la zona de influencia) y por consolidación (si hay estratos con `Cc`), con q = P/(B·L) + γ_prom·Df. Si falta `E` o el perfil es corto, aviso en lugar de error. Se verifica contra `Opciones(asentamiento_max=...)` [m] si se da. No redimensiona B por asentamiento.

`ResultadoZapata.resumen()` genera la memoria de cálculo (con capacidad portante, caso de NF y asentamientos si aplica), `.tabla_despiece()` la cartilla de hierros, `.geotecnia` el diccionario de capacidad y `.asentamientos` el de asentamientos. `.cumple` incluye los chequeos de concreto, los de anclaje y el de asentamiento máximo.

## Decisiones técnicas tomadas

- **Norma:** NSR-10 Título C (equivalente en estos chequeos a ACI 318-08). El Título H se usará para licuación y taludes.
- **Nivel freático en la capacidad portante:** q = σ'(Df) y γ_eq = [σ'(Df + B) − σ'(Df)] / B. Esto reproduce exactamente los casos I, II y III de Das y funciona con varios estratos. c y φ son los del estrato de apoyo; si hay un cambio de estrato entre Df y Df + B solo se emite un aviso (Meyerhof y Hanna está pendiente). El perfil debe llegar al menos hasta Df + B, si no se lanza `ValueError`.
- **Con momentos**, el diseño estructural usa la presión última máxima como si fuera uniforme. Es conservador y está documentado como limitación.
- **Posición de la columna:** en una zapata aislada centrada la columna siempre es interna (αs = 40). `concreto.punzonamiento(..., posicion="borde"|"esquinera")` ya calcula el perímetro de 3 o 2 lados con αs de 30 o 20, pero el diseño completo no lo usa todavía. Queda listo para las zapatas medianeras. No incluye la transferencia de momento por excentricidad del cortante (C.11.11.7).
- **Proyecto de referencia:** se revisó `santiagovasquez1/DisenioZapatasWeb` (Angular, 2020, **sin licencia**: no copiar código) solo para sacar ideas de funciones. Errores que no hay que repetir: un factor fijo de 1.4 sobre la presión de servicio y calcular d sin descontar el diámetro de la barra.
- **Taludes:** el perfil se mide desde la corona; pie en (0, 0), la masa desliza hacia −x. La base de cada dovela usa la longitud exacta del arco. En Bishop, el límite m_α ≥ 0.2 se aplica **solo** a dovelas del pie (α < 0); aplicarlo a dovelas casi verticales junto a la corona bajaba el FS hasta un 10 %. La superficie de falla es el tramo continuo del arco que sale por la corona: si el arco toca el terreno en el pie, termina ahí (círculos de pie de Taylor con el punto más bajo a la izquierda del pie). Se rechazan los círculos cuyo arco inferior llega a la vertical sin salir a la superficie. El nivel freático debe estar a la altura del pie o más abajo (`ValueError` si no).
- **Empujes:** Rankine sobre el perfil sin tracción (σ'h ≥ 0). Coulomb se calcula como Mononobe-Okabe con kh = kv = 0.
- **Asentamientos:** Schmertmann integra con el punto medio en tramos que respetan el pico de Iz y las fronteras de estratos (exacto con E constante por estrato). La consolidación usa Δσ de Boussinesq bajo el centro con la presión neta q − σ(Df).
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
| SPT: N = 20, Er = 45 %, barras de 5 m, σ' = 50 kPa | N60 = 12.75, (N1)60 = 18.03, φ = 38.99° |
| Factor de esquina de Newmark m = n = 1 / m = 2, n = 1 / m = n = 0.5 | 0.1752 / 0.1999 / 0.0840 |
| Schmertmann: zapata 2×2, Df = 1, γ = 18, q = 200, E = 20 MPa | Se = 12.97 mm (con E = 10/30 MPa en dos estratos: 20.37 mm) |
| Consolidación: H = 4, Cc = 0.3, Cr = 0.05, e0 = 0.9, σ'0 = 60, Δσ = 40 | NC 140.1 mm; OC σ'p = 120: 23.4 mm; σ'p = 80: 74.4 mm |
| Tv para U = 50 % y 90 % | 0.197 y 0.848 |
| Empuje activo arena φ = 30°, γ = 18, H = 6 (seca / NF a 3 m, γsat = 20) | 108 kN/m a 2.00 m / 140.43 kN/m a 1.769 m |
| Empuje activo arcilla c = 10, H = 6 | 215.11 kN/m a 1.630 m |
| Coulomb φ = 30°, δ = 20° / Mononobe-Okabe φ = 30°, kh = 0.2 | 0.2973 / 0.4733 |
| Taludes φ = 0, c = 50, γ = 18, H = 10: β = 90° / 75° / 60° | m = 0.2610 / 0.2192 / 0.1906 (Taylor: 0.261 / 0.219 / 0.191) |
| Arena seca φ = 30°, β = 26.57° | FS = 1.1545 (talud infinito 1.1547) |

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
12. GitHub Actions: correr pytest en cada push
13. CI: usar Python 3.10 y 3.13 y acciones actualizadas
14. Módulo de ensayos: correcciones y correlaciones del SPT
15. Módulo de asentamientos: Boussinesq, Schmertmann y consolidación
16. Asentamientos en el diseño de la zapata y en la app
17. Módulo de empujes: Rankine, Coulomb y Mononobe-Okabe
18. Módulo de taludes: Fellenius, Bishop y búsqueda del círculo crítico
19. CLAUDE.md: estado después de SPT, asentamientos, empujes y taludes
20. App: página de estabilidad de taludes

## Pendientes, en orden sugerido

1. **Validar contra un ejercicio resuelto** (Das, McCormac, Nilson) o una zapata real del usuario. Agregarlo como prueba y como fila en la tabla de validación del README.
2. **Muros de contención (`muros/`):** gravedad y voladizo; volcamiento, deslizamiento, capacidad portante (usa `empujes/` y `superficiales/capacidad`) y diseño estructural del vástago y la base (usa `estructural/`).
3. **Taludes:** sobrecargas, sismo pseudoestático (kh) y nivel freático inclinado. Luego probabilidad de falla con Monte Carlo (Phoon). La página de la app ya existe.
4. **Más páginas en la app** (`pages/`): SPT, asentamientos, empujes, muros. Usar `utilidades_app.py` para la tabla de estratos.
5. **Demo en Streamlit Community Cloud** (share.streamlit.io). El usuario conecta su cuenta.
6. **Pilotes** y **licuación** (Idriss y Boulanger con SPT, NSR-10 Título H; usa `ensayos/`).
7. **CPT** (Robertson) en `ensayos/`.
8. **Modo revisión** de zapatas: el usuario ingresa B, L, h y el refuerzo, y la herramienta solo verifica.
9. Capacidad portante en suelos estratificados (Meyerhof y Hanna); redimensionar B por asentamiento.
10. Excentricidad grande (e > B/6, contacto parcial: q_max = 2P / (3·L·(B/2 − e))).
11. Cuadro de varias zapatas con exportación a Excel; unidades tonf y kgf/cm²; transferencia de fuerzas en la base de la columna (C.15.8); presión trapezoidal real en el diseño; zapatas medianeras y combinadas.

## Ruta de aprendizaje acordada

El foco principal es la **geotecnia**, que el usuario domina. La parte estructural (concreto, muros, pórticos) acompaña. Se descartó por ahora *Functional Programming in Scala*: las ideas de funciones puras se aplican en Python.

Zapatas → perfil de suelo → ensayos y asentamientos → empujes y muros → taludes → pilotes y licuación → confiabilidad (Monte Carlo, Phoon). En paralelo, si hay tiempo: viga sobre fundación elástica (Winkler) y análisis matricial de pórticos 2D con resortes de suelo.
