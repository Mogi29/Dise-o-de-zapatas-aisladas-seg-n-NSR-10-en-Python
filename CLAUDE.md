# Contexto del proyecto: geotecnia-nsr10

Librería en Python para el diseño geotécnico según la **NSR-10**, organizada por módulos que comparten la misma descripción del suelo, con interfaz web en Streamlit. Es un proyecto de portafolio en GitHub.

- Repositorio: https://github.com/Mogi29/geotecnia-nsr10 (público, rama `main`). Antes se llamaba `Dise-o-de-zapatas-aisladas-seg-n-NSR-10-en-Python`; GitHub redirige la URL vieja.
- Paquete instalable: `geotecnia-nsr10` (versión 0.1.0), módulo de Python `geotecnia_nsr10`.
- Las preferencias personales del usuario están en `CLAUDE.local.md` (no se sube a GitHub).

## Cómo trabajar

```bash
pip install -e ".[app,dev]"    # instalación en modo editable
pytest -v                      # 210 pruebas (unos 50 s; test_app, que abre cada página, tarda unos 30)
streamlit run app.py           # interfaz web en http://localhost:8501
python ejemplos/ejemplo_basico.py
python ejemplos/ejemplo_perfil.py
```

- Cada mejora va en **su propio commit**, con un mensaje descriptivo en español, para que el historial muestre el avance.
- Toda función nueva de cálculo lleva pruebas en `tests/`, comparadas contra un valor calculado a mano o tomado de un libro. La fuente va en el comentario de la prueba. No citar números de tabla, ejemplo o página de un libro que no se haya consultado.
- Al terminar un cambio: actualizar el README (tabla "Qué hace", tabla de validación, supuestos, hoja de ruta) si corresponde.
- Comentarios, nombres de variables y documentación en español. Cada chequeo cita su numeral de la NSR-10.
- Para mover archivos usar `git mv`, para conservar el historial.
- Para revisar la app sin navegador (`streamlit.testing.v1`): `at = AppTest.from_file("app.py"); at.run(); at.switch_page("paginas/muros.py"); at.run()` y revisar `at.exception`. Si la app ya está corriendo y se cambió la librería, `ayuda_app.py` o `utilidades_app.py`, hay que reiniciar Streamlit: solo recarga las páginas. Los botones ? se prueban de a uno, con un `AppTest` nuevo para cada botón: si se hace clic en varios en la misma sesión se abren varios `st.dialog` a la vez y Streamlit da `StreamlitDuplicateElementId`, que no es un error de la app.
- Los archivos y scripts con barras invertidas (LaTeX de `ayuda/`, `\n` dentro de cadenas) se escriben con las herramientas Write o Edit, no con heredocs de Bash: en este equipo el heredoc convirtió `\\` en `\`, y `\t` y `\a` quedaron como caracteres de control en `ayuda/nsr10.md`.
- **Integración continua:** `.github/workflows/pruebas.yml` instala `.[app,dev]` y corre `pytest` (incluida la prueba de la app) con Python 3.10 y 3.13 en cada push (insignia en el README). Python 3.9 ya no existe en los servidores de GitHub; por eso `requires-python = ">=3.10"`. Estado de la última corrida: `https://api.github.com/repos/Mogi29/geotecnia-nsr10/actions/runs?per_page=1`.

## Estructura

```
geotecnia_nsr10/
  suelo/
    perfil.py            Estrato (c, phi, E, Cc, Cr, e0, ocr, cv), PerfilSuelo: nivel freático, sigma, u, sigma'
  ensayos/
    spt.py               N60 (Skempton), (N1)60 con CN de Liao y Whitman <= 1.7, phi (Hatanaka y Uchida),
                         Dr (Skempton), su (Stroud), Es (Kulhawy y Mayne); SondeoSPT sobre un perfil
    cpt.py               qt, Qtn con n iterado (Robertson 2009), Fr, Bq, Ic, zonas SBTn; su (Nkt), OCR (k),
                         phi (Kulhawy y Mayne), Dr, E'; SondeoCPT sobre un perfil (qc, fs, u2 en kPa)
    interpretacion.py    perfil_interpretado: c, phi y E promediados del SPT o CPT por estrato (cuadro Perfil de diseño)
  licuacion/
    spt.py               Youd et al. (2001): CSR (rd de Liao y Whitman), (N1)60cs por finos, CRR7.5, MSF de Idriss,
                         Ksigma; tamizado de la NSR-10 H.10.2.2.2 -> ResultadoLicuacion
    cpt.py               Robertson y Wride (1998): Kc(Ic), Qtn,cs, CRR7.5 con los mismos CSR, MSF y Ksigma
                         -> ResultadoLicuacionCPT (cuadro Licuación de la página del CPT)
  asentamientos/
    esfuerzos.py         Boussinesq integrado (Newmark) en cualquier punto por superposición; método 2:1
    inmediato.py         Schmertmann (1978): C1, C2, diagrama Iz interpolado entre L/B = 1 y 10
    consolidacion.py     consolidación primaria NC/OC por subcapas; Tv(U), U(Tv), tiempo;
                         asentamiento_en_el_tiempo (S(t) por estrato con su cv y Hdr)
  empujes/
    coeficientes.py      K0 (Jaky, OCR), Rankine (relleno inclinado), Coulomb, Mononobe-Okabe
    presiones.py         diagrama de Rankine sobre el perfil (c sin tracción, NF, sobrecarga), empuje y brazo
    franja.py            SobrecargaFranja: presión (Das Ec. 7.33) y fuerza con su posición (Jarquio), para muros
  pantallas/
    tablestacas.py       Tablestaca (arena, Rankine, NF a L1 igual a los dos lados), analizar_tablestaca:
                         voladizo (cuártica 9.16) y anclada con soporte libre (cúbica 9.67); Mmax integrando
                         el diagrama de presión neta -> ResultadoTablestaca (Das, cap. 9)
  taludes/
    circular.py          Talud, Circulo, dovelas, Fellenius, Bishop, Spencer, buscar_circulo_critico
  muros/
    geometria.py         MuroVoladizo, MuroGravedad: secciones (polígonos), área y centroide
    estabilidad.py       Relleno, SueloFundacion, plano de empuje, fuerzas, analizar_muro y verificar_muro,
                         LIMITES_NSR10 (Tabla H.6.9-1)
    diseno.py            MaterialesMuro, combinaciones de B.2.4, disenar_muro_voladizo (pantalla, puntera, talón)
  superficiales/
    capacidad.py         Meyerhof (forma De Beer, profundidad Hansen, Ngamma de Vesić);
                         capacidad_portante (suelo homogéneo) y capacidad_portante_perfil (con NF);
                         capacidad_franja_inclinada (inclinación de Meyerhof, para muros)
    dimensionamiento.py  B x L con cargas de servicio, q_ef = q_adm - gamma_prom*Df, presiones trapezoidales
    diseno.py            orquestador: Cargas, Columna, Materiales, Opciones -> ResultadoZapata
  pilotes/
    geometria.py         Pilote: sección circular o cuadrada, tipo de instalación, Ap, p, I y Ep
                         (concreto 4700 sqrt(f'c), C.8.5.1; acero 200 000 MPa)
    capacidad.py         punta (Meyerhof con ql, Vesić con Irr, SPT de Meyerhof y Briaud); fuste con
                         K sigma'v tan(delta) y L' = 15D, arcilla con alfa NSR-10, alfa Das, beta o lambda;
                         fricción negativa; FS de punta y de fuste de la NSR-10 -> ResultadoPilote
    asentamiento.py      asentamiento de un pilote: acortamiento, punta y fuste (Das); repartir_carga
    lateral.py           pilote sobre resortes de Winkler (nh·z o k constante) por elementos finitos de viga;
                         comprobación con Matlock y Reese o con la viga semi-infinita (Hetényi)
    grupo.py             GrupoPilotes (n1 × n2, separación s); eficiencias (Das, Tabla 11.17 y Ec. 11.118);
                         bloque con Nc* de la Figura 11.41 digitalizada; capacidad_grupo (H.4.4.1);
                         cargas_en_pilotes (dado rígido); asentamiento del grupo (Vesić, Meyerhof con SPT,
                         CPT) y consolidacion_grupo (carga a 2L/3 repartida 2:1)
    resortes.py          rigidez_cabeza (2x2 desde analisis_lateral) y grupo_resortes: dado rígido (u, w, giro)
                         sobre pilotes de Winkler con kv axial; cuadro "Método de resortes" de la página de grupos
    dado.py              cargas_por_pilote; disenar_dado (C.15: punzonamiento de la columna y del pilote,
                         cortante con C.15.5.4, flexión, despiece); disenar_pilote (C.15.11, Tabla C.15.11-1)
  estructural/           concreto reforzado, reutilizable en muros y dados de pilotes
    concreto.py          punzonamiento (interna/borde/esquinera), cortante en una dirección,
                         flexión (Whitney, et >= 0.005), acero mínimo, banda central;
                         resistencia_dos_direcciones y resistencia_una_direccion (Vc, también para el dado)
    barras.py            barras #4 a #8 (diámetro, área, masa kg/m), selección de barra y separación;
                         barra_por_metro (refuerzo por metro de losa o muro)
    despiece.py          longitud de desarrollo recta y con gancho, cartilla de hierros (tabla_despiece,
                         común a la zapata y al dado), cantidades
tests/                   test_perfil, test_capacidad, test_capacidad_perfil, test_concreto, test_despiece,
                         test_diseno, test_spt, test_asentamientos, test_empujes, test_taludes, test_muros,
                         test_pilotes, test_grupo_pilotes, test_licuacion, test_app (humo de la app: cada página y cada cuadro)
ejemplos/                ejemplo_basico.py (q_adm dada y suelo homogéneo), ejemplo_perfil.py (perfil y zapata con NF)
app.py                   enrutador de la app: st.navigation con los módulos agrupados por secciones
paginas/                 inicio, zapatas, pilotes, grupo_pilotes, asentamientos, muros, empujes, pantallas, taludes, licuacion, spt, cpt y ayuda
                         (una página por módulo)
ayuda/                   un archivo Markdown por tema de ayuda (texto propio, ecuaciones en LaTeX)
ayuda_app.py             ARBOL de temas, encabezado (título + botón ?), ventana de ayuda y buscador
flujo_app.py             marco de cuadros de cada módulo: Cuadro, Flujo (panel de cuadros a la derecha, dibujo
                         arriba, cuadro activo abajo, etapas opcionales), Opcion y la ventana de configuración
iconos_app.py            iconos SVG propios de las tarjetas de la página de inicio
utilidades_app.py        COLUMNAS, estratos_desde_tabla, COLORES_ESTRATOS, mostrar_tabla, config_estratos,
                         dibujar_estratos (comunes a las páginas); DEFECTOS_* y entradas_* de pilotes (los mismos
                         datos en las páginas de pilotes y de grupos), es_punta, opcion_condicion_pilote
.github/workflows/       pruebas.yml (CI)
```

Cada módulo geotécnico nuevo va en su propio subpaquete (el CPT ya está en `ensayos/`) y recibe un `PerfilSuelo`. En la app, cada módulo es una página en `paginas/` registrada en `MODULOS` de `app.py`, con su tema de ayuda en `ayuda/` agregado al `ARBOL` de `ayuda_app.py`. Los títulos de los cuadros van con `encabezado(titulo, tema)`, que pone el botón ?, y cada dato lleva `help=`.

## Convenciones

- **Unidades:** longitudes en m, fuerzas en kN, momentos en kN·m, presiones y esfuerzos en kPa, pesos unitarios en kN/m³, ángulos en grados, resistencias de materiales (f'c, fy) en MPa, áreas de acero en mm². Conversión clave: `sqrt(f'c [MPa]) * 1000` da kPa. γw = 9.81 kN/m³ (`GAMMA_W`).
- **Profundidades:** z desde la superficie hacia abajo. El nivel freático es una profundidad; `None` significa profundo.
- **Ejes:** B es el lado de la zapata en x y L el lado en y. La columna mide c1 en x y c2 en y. `Mx` produce excentricidad en x (ex = Mx/P) y `My` en y.
- **Peralte efectivo:** d = h − recubrimiento − db (promedio de las dos capas). Recubrimiento de 7.5 cm (C.7.7.1).
- **Barras:** designación colombiana en octavos de pulgada (#4 = 1/2", #5 = 5/8", ...).

## Flujo de `disenar_zapata`

Recibe exactamente una de tres fuentes de capacidad: `q_adm`, `suelo=ParametrosSuelo(c, phi, gamma, FS)` o `perfil=PerfilSuelo(...)` con `FS`.

1. Dimensiona B × L con cargas de servicio (D + L), en pasos de 5 cm. Con `suelo` o `perfil` recalcula la capacidad en cada iteración. Exige q_max ≤ q_ef y q_min ≥ 0; con `Opciones(contacto_min=f)` acepta el contacto parcial si el área en contacto es al menos f (q_max sin tracción con `presiones_suelo`).
2. Calcula la presión última con 1.4D y 1.2D + 1.6L (B.2.4) y toma la mayor.
3. Busca la h mínima (desde 0.30 m, en pasos de 5 cm) que cumple d ≥ 15 cm, punzonamiento (C.11.11.2.1), cortante en una dirección (C.11.2.1.1) y flexión controlada por tracción. Si la barra elegida es mayor que la supuesta (#5), recalcula d.
4. Selecciona barras: As ≥ As_req y As_min = ρmin·b·h (C.7.12.2.1: 0.0018 con fy = 420), s ≤ min(3h, 45 cm), con separación práctica mínima de 10 cm.
5. Si la zapata es rectangular, reparte el acero de la luz corta en banda central con fracción 2/(β+1) (C.15.4.4.2).
6. Despiece: anclaje recto si ld cabe desde la cara de la columna; si no, gancho a 90° (ldh, extensión 12db); si tampoco cabe, se agranda 5 cm el lado de esas barras y se repite el diseño estructural (con aviso); solo queda "insuficiente" si la zapata llega a 10 m. Calcula longitudes, pesos, kg de acero, m³ de concreto y cuantía.
7. Solo con `perfil`: asentamiento inmediato (Schmertmann, si hay `E` en la zona de influencia) y por consolidación (si hay estratos con `Cc`), con q = P/(B·L) + γ_prom·Df. Si falta `E` o el perfil es corto, aviso en lugar de error. Se verifica contra `Opciones(asentamiento_max=...)` [m] si se da. No redimensiona B por asentamiento.

`ResultadoZapata.resumen()` genera la memoria de cálculo (con capacidad portante, caso de NF y asentamientos si aplica), `.tabla_despiece()` la cartilla de hierros, `.geotecnia` el diccionario de capacidad y `.asentamientos` el de asentamientos. `.cumple` incluye los chequeos de concreto, los de anclaje y el de asentamiento máximo.

## Decisiones técnicas tomadas

- **Norma:** NSR-10 Título C para el concreto (equivalente en estos chequeos a ACI 318-08) y Título H para la geotecnia: factores de seguridad de capacidad portante (Tabla H.4.7-1), pilotes (H.4.4, H.4.7.2 y H.4.7.3), grupos de pilotes (H.4.4.1, H.4.8.4 y H.4.9.2), muros (H.6 y Tabla H.6.9-1), coeficiente sísmico (H.5.2.5) y taludes (Tabla H.2.4-1). Los numerales se verificaron en `../libros/NSR-10.pdf`; `ayuda/nsr10.md` tiene la lista.
- **Nivel freático en la capacidad portante:** q = σ'(Df) y γ_eq = [σ'(Df + B) − σ'(Df)] / B. Esto reproduce exactamente los casos I, II y III de Das y funciona con varios estratos. c y φ son los del estrato de apoyo; si hay un cambio de estrato entre Df y Df + B solo se emite un aviso (Meyerhof y Hanna está pendiente). El perfil debe llegar al menos hasta Df + B, si no se lanza `ValueError`.
- **Excentricidad grande:** `presiones_suelo(P, Mx, My, B, L)` da (q_max, q_min, fracción en contacto) sin tracción. En una dirección es exacta (contacto 3(B/2 − e)); en dos se resuelve el plano de presiones en una malla de 60 × 60 con Newton y búsqueda lineal (sin ella la iteración del conjunto activo oscilaba con n = 60); se valida con la pirámide de una esquina (q_max = 6P/(ab)). Por defecto `contacto_min = None` y se exige el núcleo, como antes. La presión última siempre se calcula sin tracción. Al agrandar L por el ancho de la columna ahora también se recalculan q_max y q_min (antes quedaban las del L anterior).
- **Presión real en el diseño estructural:** `plano_presiones` da el plano q = max(0, a + b x + c y) de cada combinación mayorada (lineal, triangular exacto o el numérico del contacto parcial). `_solicitaciones` lo integra con el punto medio (40 × 40 por zona): punzonamiento Pu − ∫ dentro de b0, cortante más allá de d de la cara y momento en la cara, el mayor de los dos lados y de las dos combinaciones. A las funciones de `concreto` se les pasa la presión uniforme equivalente que da ese Vu, así que no cambiaron. Sin momentos el resultado es idéntico al anterior. `qu` del resultado sigue siendo la presión máxima (para la memoria). Con momentos, el punzonamiento suma la transferencia por excentricidad del cortante (C.11.11.7.1 y .2, Ec. C.11-37, C.11-38 y C.13-1, verificadas en el PDF): `concreto.esfuerzo_punzonamiento` con el momento completo de la columna (no se descuenta la reacción dentro de b0) y los dos momentos sumados en la esquina; `relacion` pasa a ser vu / phi vn. Solo para columna interior.
- **Posición de la columna:** en una zapata aislada centrada la columna siempre es interna (αs = 40). `concreto.punzonamiento(..., posicion="borde"|"esquinera")` ya calcula el perímetro de 3 o 2 lados con αs de 30 o 20, pero el diseño completo no lo usa todavía. Queda listo para las zapatas medianeras. No incluye la transferencia de momento por excentricidad del cortante (C.11.11.7).
- **Proyecto de referencia:** se revisó `santiagovasquez1/DisenioZapatasWeb` (Angular, 2020, **sin licencia**: no copiar código) solo para sacar ideas de funciones. Errores que no hay que repetir: un factor fijo de 1.4 sobre la presión de servicio y calcular d sin descontar el diámetro de la barra.
- **Taludes:** el perfil se mide desde la corona; pie en (0, 0), la masa desliza hacia −x. La base de cada dovela usa la longitud exacta del arco. En Bishop, el límite m_α ≥ 0.2 se aplica **solo** a dovelas del pie (α < 0); aplicarlo a dovelas casi verticales junto a la corona bajaba el FS hasta un 10 %. La superficie de falla es el tramo continuo del arco que sale por la corona: si el arco toca el terreno en el pie, termina ahí (círculos de pie de Taylor con el punto más bajo a la izquierda del pie). Se rechazan los círculos cuyo arco inferior llega a la vertical sin salir a la superficie. El nivel freático debe estar a la altura del pie o más abajo (`ValueError` si no). Spencer: para cada θ se itera el FS de momentos y el de fuerzas (mismo límite m ≥ 0.2 en el pie) y se busca el cambio de signo de su diferencia desde θ = 0 hasta 60° y luego hasta −10°, con bisección; con φ = 0 en toda la superficie devuelve el FS exacto con θ = None (en círculos profundos la ecuación de fuerzas no tiene solución). `buscar_circulo_critico(..., "spencer")` busca con Bishop y calcula Spencer en ese círculo.
- **Licuación:** procedimiento simplificado del NCEER (Youd et al., 2001), que la NSR-10 H.7.4.5 admite como método determinístico reconocido; no hay ejemplo resuelto en `../libros` (Das no trae, el PDF de Phoon es una muestra de 55 páginas), así que las pruebas son cálculos a mano. rd de Liao y Whitman hasta 30 m (0.5 debajo), MSF de Idriss, Kσ de Hynes y Olsen solo con σ'v > 100 kPa (f = 0.7 por defecto). No se evalúan los ensayos sobre el NF, en estratos con φ = 0 y c > 0 (la NSR-10 pide IP, wn y LL) ni con (N1)60cs ≥ 30. El FS mínimo lo da el usuario (1.0 por defecto): la NSR-10 no lo fija. amax la da el usuario (microzonificación, respuesta de sitio o Aa·Fa).
- **CPT:** Robertson (2009) con n iterado desde 1 (tolerancia 1e-6); Ic < 2.6 granular (phi, Dr, E') y Ic >= 2.6 fino (su, OCR >= 1). Las ecuaciones son las de la guía de Robertson y Cabal (no está en `../libros`): las pruebas son cálculos a mano. La página recibe qc en MPa y lo pasa a kPa; u2 vacío = 0 (sin Bq).
- **Empujes:** Rankine sobre el perfil sin tracción (σ'h ≥ 0). Coulomb se calcula como Mononobe-Okabe con kh = kv = 0.
- **Asentamientos:** Schmertmann integra con el punto medio en tramos que respetan el pico de Iz y las fronteras de estratos (exacto con E constante por estrato). La consolidación usa Δσ de Boussinesq bajo el centro con la presión neta q − σ(Df); con `limite_influencia = f` solo cuentan las subcapas por encima del primer Δσ < f σ'0 (en la página, 0 = sin límite; la zapata no lo usa). En el tiempo, cada estrato con Cc consolida por separado con su cv y su espesor bajo la base (Hdr = H/2 con drenaje doble, H con simple); el inmediato cuenta completo desde t = 0. La página de asentamientos recibe la presión bruta q, no las cargas; la columna `cv [m2/año]` está en `COLUMNAS` de `utilidades_app.py` (las tablas de zapatas y grupos la tienen vacía).
- **Muros:** origen en la punta de la puntera y momentos respecto a ella. Voladizo: Rankine sobre el trasdós virtual (vertical por el extremo del talón), H' = H + talón·tan α y empuje inclinado α; el suelo sobre el talón es peso estabilizante. Gravedad: Coulomb sobre la cara trasera prolongada hasta la base, δ = 2φ/3 por defecto, sin contar el suelo sobre la cara trasera ni sobre el talón. Sismo: incremento de Mononobe-Okabe a 0.6H' más la inercia kh·W del muro y del suelo sobre el talón, con los pesos por (1 − kv). Deslizamiento con k1 = k2 = 2/3 y **sin** pasivo (H.6.7 b); el FS con pasivo solo se informa. La sobrecarga vertical sobre el talón solo entra en la capacidad portante. Capacidad portante: Meyerhof para franja con B' = B − 2e, q = γ·D y factores de inclinación de Meyerhof. Diseño del voladizo con B.2.4-2 y B.2.4-7 (esta solo si kh > 0): la pantalla con su propio empuje de Rankine; puntera y talón con la presión de contacto mayorada, integrada numéricamente. Das 8.1 usa Ka = 0.3532 de su tabla (Rankine da 0.3495): la prueba lo impone con `Relleno(Ka=...)`.
- **Pilotes:** un pilote individual. La punta y el fuste se evalúan por separado y con FS distintos (H.4.4 y H.4.4.1): punta con la Tabla H.4.7-1 (3.0 / 2.5 / 1.5) y fuste con los valores de diseño de la Tabla H.2.4-1 (1.50 / 1.25 / 1.10), como pide H.4.7.2; `FS_punta` y `FS_fuste` aceptan otros valores (con pruebas de carga se pueden bajar hasta el 80 %, H.4.7.3). Q_adm = Qp/FSp + Qs/FSs y Q_adm neta = Q_adm − Qn. La Ec. H.4.7-2 (τL = 2/3 τF) se interpreta como tan δ' = 2/3 tan φ' y adhesión 2/3 c'; `relacion_delta` permite usar δ' = r·φ' como Das. Arcilla: α de la Ec. H.4.7-3 por defecto, α de Das, β o λ (λ exige que todo el fuste sea arcilla). Arena: K = 1.0, 1.2 o 1.4 veces K0 = 1 − sen φ' según el tipo de pilote (valores medios de los rangos de Das) y σ'v constante por debajo de L' = 15D, medido desde la superficie; el fuste solo se parte en L' si allí hay suelo con fricción. La fricción se integra exacta por tramos. Meyerhof: Nq* interpolado en escala logarítmica, solo de 20° a 45° (fuera de ese rango el error pide Vesić), con el límite ql. Vesić necesita E en el estrato de la punta; en arcilla Irr = 347 cu/pa − 33, entre 1 y 300. Son avisos, no errores: punta limitada por ql, suelo c-φ en la punta, Vesić fuera de 25° a 45° y cambio de estrato a menos de 4D bajo la punta. Fricción negativa: el usuario da el plano neutro; los tramos de arriba suman Qn y no resistencia. Asentamiento (Das): la carga se reparte entre punta y fuste en proporción a Qp y Qs, con ξ = 0.6 e Iwp = 0.85 por defecto; la página usa Q + Qn. Carga lateral: elementos de viga de Hermite sobre resortes de Winkler (matriz consistente con Gauss de 4 puntos), resueltos con Cholesky en banda en Python puro, porque la librería no tiene dependencias (`dependencies = []`). Convención de Das: M positivo actúa en el sentido de H; con cabeza empotrada se anula el giro y se ignora M. Se compara con Matlock y Reese (k = nh·z, cabeza en la superficie, L ≥ 5T) o con la viga semi-infinita (k constante, βL ≥ π). Solo se mal condiciona con E absurdos (1e12).
- **Grupos de pilotes:** n1 × n2 pilotes iguales con la misma separación s en x y en y (Das, Figura 11.37); el bloque mide (n1 − 1)s + D por (n2 − 1)s + D. La capacidad (H.4.4.1 b) es la menor de la suma de los pilotes, el bloque y la suma por la eficiencia η ≤ 1, que se aplica al grupo completo y no a subgrupos (Converse-Labarre por defecto; también Los Angeles, Seiler y Keeney, el bloque simplificado de la Ec. 11.118 o "ninguna", para pilotes de punta). Bloque: en arcilla, cu en el perímetro y cu Nc* en la base, con Nc* de la Figura 11.41 digitalizada (o el que dé el usuario); en suelos con fricción, la fricción unitaria y la qp del pilote. El bloque usa los FS de H.4.7: la base con el de la punta y el perímetro con el del fuste. La carga de arrastre del grupo es n Qn (conservador). Reparto con el dado rígido, por elasticidad: P/n ± Mx x/Σx² ± My y/Σy²; con una sola fila en una dirección no se acepta momento en esa dirección (`ValueError`). Asentamiento elástico: Vesić √(Bg/D) se, Meyerhof con N60 e I = 1 − L/(8Bg) ≥ 0.5, y CPT. Consolidación (Das): carga neta a z_cabeza + 2L/3 repartida 2:1, cada estrato con Cc en su punto medio (así se reproduce el ejemplo 11.20) o en subcapas.
- **Método de resortes (grupos):** plano x-z; la rigidez de la cabeza se invierte de la flexibilidad con H = 1 y M = 1 en cabeza libre, con phi = −dy/dz como giro conjugado del M de Das; el giro del dado omega baja el lado +x (mismo sentido que Mx) y la cabeza gira phi = omega. kv lo da el usuario (en la página, Q/se con el asentamiento de Das bajo D + L por pilote). Los pilotes con la misma x se suman como si estuvieran en el plano. No hay prueba con un libro: se valida con el dado rígido (articulada, H = 0) y con kv → ∞ (empotrado con H/n).
- **Dado y pilote (C.15):** el dado es una zapata sobre pilotes. Las reacciones mayoradas (1.4D y 1.2D + 1.6L) salen solo de las cargas de la columna, repartidas con el dado rígido y concentradas en el centro de cada pilote (C.15.2.3); el peso propio del dado no entra porque se cancela con su propio peso en cortantes y momentos, y las reacciones de tracción no se restan. Borde por defecto D (no menos de D/2 + 7.5 cm); recubrimiento inferior de 0.15 m, que incluye los 0.10 m de empotramiento del pilote. Se busca la menor h desde 0.40 m, en pasos de 5 cm, que cumple el punzonamiento de la columna (αs = 40) y del pilote más exigido (sección recortada por los bordes del dado, αs = 40, 30 o 20; el pilote circular como un cuadrado de igual área), el cortante en una dirección a d de la cara con la fracción de C.15.5.4, la flexión en la cara de la columna y los 300 mm sobre el refuerzo (C.15.7). Siempre se usa C.11.11 con C.15.5.4; si hay pilotes a menos de 2(h − empotramiento) del eje de la columna solo se avisa que C.15.5.3 también permite el puntal-tensor. Las barras de una dirección sin momento (dado de una sola fila) no requieren anclaje, porque no tienen tracción calculada (C.12.1.1). El refuerzo del pilote se ancla en el dado (C.15.11.2) con h − empotramiento − 7.5 cm disponibles. Pilote: esfuerzos axiales de C.15.11.3 (Ec. C.15-2 a C.15-6; si hay tracción se arma en toda la longitud), Tabla C.15.11-1 para los vaciados en sitio, C.15.11.5.4 para los prefabricados, separación libre de C.7.6.3 y φPn,max de la Ec. C.10-2 solo como referencia; C.21.12.4.4 (DES) y la flexión de C.15.11.4 son avisos. En la página, el diseño del dado y del pilote se repite hasta 3 veces para que el anclaje en el dado se revise con la barra que resulta del pilote, y las cargas de los pilotes incluyen el peso del dado y del relleno encima. El asentamiento del grupo en la página es el mayor de los elásticos (Vesić con el se del pilote bajo Q/n + Qn; Meyerhof y CPT solo si se dan N60 o qc) más la consolidación con la carga neta Q − σ'(z_cabeza) × área del dado, y se compara con un máximo que da el usuario (50 mm por defecto; H.4.9.2 limita el total calculado a 20 años a 300 mm o 150 mm).
- **App y ayuda:** el usuario usa sobre todo GEO5 y le gustan sus módulos y su ayuda con el signo ?. La app sigue esa idea: módulos en el menú lateral (`st.navigation` con secciones) y ayuda en tres niveles: `help=` en cada dato, botón ? por cuadro que abre `st.dialog` con la teoría, y página de ayuda con árbol y buscador (el tema va en `?tema=`). Los textos son propios; de GEO5 solo se toman ideas. Detalles de Streamlit 1.67: `encabezado` usa `st.container(horizontal=True)` porque con `st.columns` el botón ? quedaba sin espacio en columnas angostas; las tablas de resultados van con `mostrar_tabla`, que pasa `placeholder="—"` (`st.dataframe` escribe None en las celdas vacías y el `na_rep` del Styler no lo cambia). La clave del botón ? sale del tema y del título, así que dos `encabezado` con el mismo título y tema en una página dan `StreamlitDuplicateElementKey`. Los valores por defecto de cada página deben dar un caso que cumpla, para que la demostración se vea bien.
- **Marco de cuadros (`flujo_app.py`):** la página de inicio es una cuadrícula de tarjetas como el lanzador de GEO5. Cada módulo usa `Flujo(pagina, CUADROS, comun={...}, etapa={...})`: panel de cuadros a la derecha en el orden del flujo de trabajo de GEO5 (Proyecto, Configuración, perfil y suelos, agua, geometría, cargas, métodos; luego los cuadros de resultados, cada uno con sus propios parámetros arriba, y la memoria al final), el dibujo del modelo siempre arriba (`f.dibujo`) y el cuadro activo abajo (`f.cuadro`). Los datos se guardan en `st.session_state["_flujo_{pagina}"]`; un dato vive en `comun` o en la etapa según dónde esté su valor por defecto, y una etapa nueva copia la activa. `f.widget(st.number_input, "nombre", etiqueta, ...)` crea el widget sin `value` (lo siembra desde el almacén) y guarda el valor; `f.tabla` hace lo mismo con `st.data_editor` sobre una copia base fija. Los valores por defecto que dependen de otros datos son `None` con `placeholder` (Es, nh, delta, borde, construcción). La configuración se edita en `st.dialog` y solo se guarda con Aceptar. El cuadro de memoria usa `f.memoria(texto, titulo)`: muestra el texto y los botones de descarga en .txt y .docx (`memoria_docx`, python-docx del extra `app`; si no está instalado solo se ofrece el .txt). El autor del .docx es el del cuadro Proyecto (la app lo genera para cualquier usuario), con `comments` vacío. Etapas: empujes (NF y sobrecarga), taludes (agua) y muros (sobrecarga y sismo); zapatas, pilotes, grupos, asentamientos, SPT, CPT y licuación no las usan. Para probar todos los cuadros sin navegador: hacer clic en cada botón `{pagina}_cuadro_{clave}` con `AppTest` y revisar `at.exception` y `at.error`.
- **Pantallas:** solo arena (c' = 0), el mismo phi arriba y abajo del dragado, NF a L1 y al mismo nivel a los dos lados (o sin agua: L2 = 0 y gamma bajo el dragado). Las raíces de la cuártica y de la cúbica se buscan por bisección. El momento se integra con el trapecio en 4000 pasos (el ancla como carga puntual). Das redondea L4 (4.8 y 2.7 en los ejemplos 9.1 y 9.5; sus propias ecuaciones dan 4.747 y 2.682), por eso su F y su Mmax del 9.5 (115 y 344.9) difieren de los exactos (116.1 y 352.0). Faltan: arcilla (Das 9.6 y 9.15), soporte fijo, reducción de momentos de Rowe, anclas y estabilidad general.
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
| Zapata 2 × 2, Pu = 1000, Mux = 200, columna 0.4, d = 0.4 | Vu punzonamiento 840, cortante 296 kN; Mu cara 230.4 (x) y 160 kN·m (y) |
| Punzonamiento con Mux = 200, Vu = 840, columna 0.4, d = 0.4 | γv = 0.4, Jc = 0.145067, vu = 876.84 kPa |
| Tv para U = 50 % y 90 % | 0.197 y 0.848 |
| Arcilla de 4 m bajo la base, cv = 1.5, t = 0.197·4/1.5 años | U = 50 % (drenaje doble), 25.0 % (simple) |
| Empuje activo arena φ = 30°, γ = 18, H = 6 (seca / NF a 3 m, γsat = 20) | 108 kN/m a 2.00 m / 140.43 kN/m a 1.769 m |
| Empuje activo arcilla c = 10, H = 6 | 215.11 kN/m a 1.630 m |
| Coulomb φ = 30°, δ = 20° / Mononobe-Okabe φ = 30°, kh = 0.2 | 0.2973 / 0.4733 |
| Taludes φ = 0, c = 50, γ = 18, H = 10: β = 90° / 75° / 60° | m = 0.2610 / 0.2192 / 0.1906 (Taylor: 0.261 / 0.219 / 0.191) |
| Arena seca φ = 30°, β = 26.57° | FS = 1.1545 (talud infinito 1.1547) |
| Das 8.1, muro en voladizo, relleno a 10° (Ka = 0.3532 del libro) | ΣV = 470.71, ΣMR = 1130.02, ΣMo = 382.79; FS volcamiento 2.95, deslizamiento con pasivo 2.70; e = 0.411 m; q = 190.2 / 45.13 kPa; qu = 567.41 kPa, FS 2.98 |
| Das 8.2, muro de gravedad, Coulomb θ = 15°, δ = 2φ/3 | Ka = 0.4023; ΣV = 360.77, ΣMR = 731.54, ΣMo = 274.45; FS volcamiento 2.67, deslizamiento 2.84 con pasivo y 1.37 sin pasivo; e = 0.483 m |
| Mononobe-Okabe en el trasdós virtual, φ = 30°, kh = 0.15 | KAE = 0.4329 |
| Das 7.8 y 7.9, franja a' = 2, b' = 1, q = 40, H = 6 | P = 45.61 kN/m (libro 45.63, ángulos redondeados) a 3.96 m de la base |
| Das 11.1, pilote de 0.45 × 0.45 m, L = 15 m, arena φ = 35° | Meyerhof Qp = 1014 kN (limitada por ql); Vesić Ir = 56, Irr = 41.3, Qp = 1738 kN (el libro da 1559) |
| Das 11.2, tubo de 406 mm en arcilla, cu = 100 kPa en la punta | Qp = 116.5 kN (Meyerhof), 149.0 kN (Vesić, Irr = 300) |
| Das 11.3 y 11.4, SPT: N60 = 24 en la punta y 15 en el fuste | Qp = 893 / 575 kN; Qs = 556 / 911 kN (Meyerhof / Briaud) |
| Das 11.5, arena con K = 1.3, δ' = 0.8φ', L' = 15D | Qs = 1659 kN |
| Das 11.7, arcilla de tres estratos, L = 30 m | Qs = 1538 (alfa), 1727 (lambda), 2670 kN (beta) |
| Arena con NF, tan δ' = 2/3 tan φ' y adhesión 2/3 c' (NSR-10) | Igual a la integración manual del diagrama de σ'v |
| Das 11.10, pilote octogonal de 21 m | se1 = 3.53, se2 = 15.5, se3 = 0.84 mm; total 19.82 mm |
| Das 11.11, perfil HP de 25 m en arena, nh = 12 000 kN/m³ | T = 1.16 m; 8 mm en la cabeza con Qg = 53.6 kN; Mmax = 240.2 kN·m con Qg = 268.2 kN |
| Viga semi-infinita (Hetényi), cabeza libre y empotrada | y0 = 2Hβ/k y Hβ/k, Mmax = 0.3224 H/β, M0 = −H/(2β); elementos finitos con error menor que 1e-5 |
| Matlock y Reese con momento en la cabeza y con cabeza empotrada | Elementos finitos dentro del 0.5 % |
| Das 11.18, grupo de 3 × 4 pilotes de 356 mm en dos arcillas | Suma 14 297 kN (libro 14 011 con α = 0.51); bloque 19 208 kN con Nc* = 8.73 (19 217 kN con el 8.75 del libro) |
| Das 11.19, Vesić con Bg = 7D | 52.09 mm con se = 19.69 mm (libro); 52.44 mm con se = 19.82 mm |
| Das 11.20, consolidación del grupo en tres arcillas | 162.4 + 15.7 + 5.4 = 183.5 mm |
| Eficiencias de un grupo de 3 × 3, D = 0.4, s = 1.2 | Converse-Labarre 0.7269, Los Angeles 0.7918, Seiler y Keeney 0.7087, bloque 0.990 |
| Dado rígido de 3 × 2, s = 1.5, P = 1800, Mx = 270, My = 135 | 375 / 225 kN |
| Dado de 2 × 2, D = 0.5, s = 1.5, PD = 1200, PL = 600, f'c = 28 | B = L = 2.50 m, h = 0.65 m (con 0.60 falla el punzonamiento), Mu = 600 kN·m |
| Pilote vaciado en sitio, D = 0.5, L = 15, DMO | 5 #5 (995 mm²) en los 7.50 m superiores; estribos #3 cada 75 mm en 1.20 m |

**Validación con libros:** Das ya está en `../libros`. Los muros se validaron con sus ejemplos 8.1 y 8.2, los pilotes con los ejemplos 11.1 a 11.5, 11.7, 11.10 y 11.11 y los grupos con los ejemplos 11.18 a 11.20 (capítulos 8 y 11 de la edición SI). Dos errores del libro, documentados en `tests/test_pilotes.py`: en el 11.1(b) escribe σ'o = 139.96 kPa, pero su propia fórmula da 157.49 kPa, y por eso su Qp es 1559 kN en vez de 1738 kN; en el 11.10 calcula se1 = 3.53 mm pero suma 3.35 mm, y su total es 19.69 mm en vez de 19.82 mm. En los grupos (documentado en `tests/test_grupo_pilotes.py`): en el 11.18 toma α = 0.51 aunque su tabla interpolada da 0.525, por eso su suma es 14 011 kN y no 14 297 kN, y lee Nc* = 8.75 donde la figura digitalizada da 8.73; el 11.19 arrastra el se = 19.69 mm del 11.10. La zapata se validó con el ejemplo 3.3 (edición SI) y los apéndices A.5 y A.6 de la edición de 2016 (`tests/test_zapata_das.py`). Errores del libro: en el 3.3 escribe Fqd = 1 + 1.05/B, que sale de Df = 4 pies (con Df = 1.22 m es 1 + 0.32/B, y B = 1.36 m en vez de 1.3 m); en el A.5 calcula el acero mínimo con b·d y redondea b0 a 4.65 m. Esa validación mostró que la cuantía mínima estaba mal para fy ≤ 420: ahora `concreto.cuantia_minima` aplica C.7.12.2.1 (0.0020 con Grado 280 o 350, 0.0018 con Grado 420 y 0.0018·420/fy ≥ 0.0014 con fy > 420), también en la repartición de los muros.

## Libros disponibles en `../libros`

Das, *Principles of Foundation Engineering*: edición SI (`1739922082.pdf`, 815 páginas; el capítulo 8 es muros de contención y el 11 cimentaciones con pilotes) y edición de 2016 (`file_1712348419QDvNE.pdf`). Fluent Python (Ramalho), Numerical Methods in Engineering with Python 3 (Kiusalaas), Python for Data Analysis (McKinney), Reliability-Based Design in Geotechnical Engineering (Phoon), NSR-10 (`NSR-10.pdf`). El libro de Fenton y Griffiths no está: solo se consigue en préstamo en Internet Archive (no descargable; no intentar descargarlo).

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
21. Módulo de muros de contención: estabilidad y diseño estructural
22. App por módulos con ayuda en tres niveles; páginas de muros, empujes y SPT
23. Módulo de pilotes: capacidad axial con la NSR-10, asentamiento y carga lateral
24. Grupos de pilotes: capacidad, asentamiento, dado y diseño estructural del pilote
25. App: página de inicio con cuadrícula de tarjetas de módulos
26. App: marco de cuadros y etapas en todos los módulos
27. Validar phi, c y Cr de los estratos y el perfil de los taludes
28. Zapatas: agrandar el lado cuyas barras no alcanzan a anclarse
29. Validar FS de los pilotes y gamma_sat bajo el nivel freático
30. Descripción del paquete al día y Materiales y Opciones inmutables
31. CI: prueba de humo de la app con todas las páginas y cuadros
32. Módulo de licuación con el SPT (Youd et al., 2001) y su página
33. Página de asentamientos y asentamiento en el tiempo por estrato
34. Ensayo CPT: clasificación de Robertson, correlaciones y su página
35. Licuación con el CPT (Robertson y Wride, 1998)
36. Descarga de la memoria de cálculo en texto y en Word
37. Zapatas: contacto parcial con excentricidad grande
38. Zapatas: diseño estructural con la distribución real de presiones
39. Zapatas: transferencia de momento en el punzonamiento (C.11.11.7)
40. Zapata validada con Das (3.3, A.5 y A.6) y cuantía mínima de C.7.12.2.1
41. Perfil de diseño interpretado desde el SPT o el CPT
42. Muros: sobrecarga en franja (Das 7.6, Jarquio)
43. Consolidación: límite de la zona de influencia
44. Taludes: método de Spencer
45. Módulo de pantallas: tablestacas en arena en voladizo y ancladas
46. Grupos de pilotes: método de resortes con dado rígido

## Pendientes, en orden sugerido

1. **Muros:** longitudes de desarrollo, traslapos, despiece y cantidades (reusar `estructural/despiece.py`); llave de cortante; relleno con nivel freático; estabilidad general con un círculo que pase bajo el muro (usa `taludes/`).
2. **Taludes:** sobrecargas, sismo pseudoestático (kh) y nivel freático inclinado. Luego probabilidad de falla con Monte Carlo (Phoon).
3. **Memoria en PDF** (la descarga en .txt y Word ya está) y memoria en taludes y empujes, que no tienen.
4. **Demo en Streamlit Community Cloud** (share.streamlit.io). El usuario conecta su cuenta.
5. **Licuación:** la evaluación con el SPT ya está (Youd et al., 2001); faltan el asentamiento y el corrimiento lateral después de la licuación, Idriss y Boulanger como segundo método (la licuación con el CPT ya está). Los grupos de pilotes, el dado y el diseño estructural del pilote ya están; faltan en pilotes: curvas p-y no lineales, capacidad a tracción, punta cerca de un cambio de estrato (hoy solo da un aviso), flexocompresión del pilote con la carga lateral (C.15.11.4), dado con puntal-tensor (Apéndice C-A), punzonamiento combinado de pilotes cercanos y C.15.8.
6. **CPT:** la clasificación y las correlaciones ya están; falta usarlo en la capacidad de pilotes (LCPC o Eslami-Fellenius).
7. **Modo revisión** de zapatas: el usuario ingresa B, L, h y el refuerzo, y la herramienta solo verifica.
8. Capacidad portante en suelos estratificados (Meyerhof y Hanna); redimensionar B por asentamiento.
9. Zapatas medianeras y esquineras: punzonamiento de borde con C.11.11.7 y presiones con la columna excéntrica.
10. Cuadro de varias zapatas con exportación a Excel; unidades tonf y kgf/cm²; transferencia de fuerzas en la base de la columna (C.15.8); presión trapezoidal real en el diseño; zapatas medianeras y combinadas.

## Ruta de aprendizaje acordada

El foco principal es la **geotecnia**, que el usuario domina. La parte estructural (concreto, muros, pórticos) acompaña. Se descartó por ahora *Functional Programming in Scala*: las ideas de funciones puras se aplican en Python.

Zapatas → perfil de suelo → ensayos y asentamientos → empujes y muros → taludes → pilotes y grupos de pilotes (hecho) y licuación → confiabilidad (Monte Carlo, Phoon). En paralelo, si hay tiempo: viga sobre fundación elástica (Winkler; `pilotes/lateral.py` ya tiene el elemento de viga sobre resortes y el solucionador en banda, que se pueden reutilizar para vigas de cimentación) y análisis matricial de pórticos 2D con resortes de suelo.
