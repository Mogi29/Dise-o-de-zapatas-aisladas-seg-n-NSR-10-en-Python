Capacidad de un **pilote individual** a carga axial de compresión. Como pide
la NSR-10 (H.4.4), la resistencia por **punta** $Q_p$ y la de **fricción** o
fuste $Q_s$ se calculan por separado, cada una con su factor de seguridad.

#### Datos

- **Perfil**: los estratos del perfil común. En arcillas saturadas cargadas
  rápidamente (análisis no drenado) se pone $\phi = 0$ y $c = c_u$; en arenas y
  demás suelos drenados, $c'$ y $\phi'$. El módulo E solo lo usan Vesić y el
  asentamiento, y el OCR solo el método beta.
- **Tipo de pilote**: define el $K$ por defecto. Al hincarse, el pilote
  desplaza y densifica el suelo y la presión lateral sube; al preexcavar, el
  suelo se relaja.
- **Cabeza bajo la superficie** (dado enterrado): el fuste se cuenta desde la
  cabeza y los esfuerzos, desde la superficie del perfil.

#### Punta

- **Meyerhof**, suelo con fricción: $Q_p = A_p\,q'\,N_q^* \le A_p\,q_l$, con la
  resistencia límite $q_l = 0.5\,p_a\,N_q^*\tan\phi'$ y $N_q^*$ de la Tabla 11.5
  de Das ($\phi'$ de 20° a 45°). Arcilla: $Q_p = 9\,c_u\,A_p$.
- **Vesić** (expansión de cavidades), suelo con fricción:
  $Q_p = A_p\,\sigma'_o\,N_\sigma^*$, con $\sigma'_o = \tfrac{1 + 2K_0}{3}\,q'$ y
  $N_\sigma^*$ función del índice de rigidez reducido
  $I_{rr} = I_r/(1 + I_r\Delta)$, donde $I_r = E_s/[2(1 + \mu_s)\,q'\tan\phi']$.
  Arcilla: $N_c^* = \tfrac{4}{3}(\ln I_{rr} + 1) + \tfrac{\pi}{2} + 1$, con
  $I_{rr} = 347\,c_u/p_a - 33 \le 300$.
- En suelos $c'$-$\phi'$ se suma $c'N_c^*$, con $N_c^* = (N^* - 1)\cot\phi'$.

$q'$ es el esfuerzo vertical efectivo en la punta y $p_a = 100$ kPa. Si hay un
estrato más débil a menos de unos 4D bajo la punta, la resistencia real puede
ser menor: la aplicación lo avisa.

#### Fricción

$Q_s = \sum p\,f\,\Delta L$, integrada por tramos entre las fronteras de
estratos, el nivel freático y la profundidad crítica.

- **Suelos con fricción**: $f = K\,\sigma'_v\tan\delta' + \tfrac{2}{3}c'$. La
  NSR-10 (H.4.7.2, Ec. H.4.7-2) toma la resistencia de la interfaz como 2/3 de
  la del suelo, $\tau_L = \tfrac{2}{3}\tau_F$, es decir
  $\tan\delta' = \tfrac{2}{3}\tan\phi'$ y adhesión $\tfrac{2}{3}c'$. También se
  puede usar $\delta' = r\,\phi'$ con $r$ entre 0.5 y 0.8 (Das).
- $K$ por defecto: $K_0 = 1 - \sin\phi'$ en pilotes preexcavados, $1.2K_0$ en
  hincados de bajo desplazamiento y $1.4K_0$ en hincados de alto
  desplazamiento (los valores medios de los rangos que da Das).
- Bajo la **profundidad crítica** $L' = 15D$ el esfuerzo $\sigma'_v$ se deja
  constante, así que la fricción deja de crecer (Das). Se puede desactivar.
- **Arcillas** ($\phi = 0$), tres métodos:
  - alfa: $f = \alpha\,c_u$, con la expresión de la NSR-10 (Ec. H.4.7-3)
    $\alpha = 0.2 + 0.8\,e^{\,0.35 - 2S_u/P_A} \le 1.0$ o con la Tabla 11.10 de Das.
  - beta, en esfuerzos efectivos: $f = (1 - \sin\phi_R)\tan\phi_R\sqrt{OCR}\;\sigma'_v$,
    con $\phi_R$ el ángulo de fricción drenado de la arcilla remoldeada.
  - lambda: $f_{prom} = \lambda\,(\bar\sigma'_v + 2\bar c_u)$, con $\lambda$ según la
    longitud (Tabla 11.9 de Das) y los promedios a lo largo del fuste. Solo
    sirve si todo el fuste está en arcilla.

#### Fricción negativa

Si el suelo de arriba se asienta más que el pilote (rellenos recientes,
arcillas que se consolidan, descenso del nivel freático), lo arrastra hacia
abajo. Se da la profundidad del **plano neutro**: por encima, la fricción no
resiste sino que carga el pilote con $Q_n$, que se resta de la capacidad
admisible y se suma a la carga del asentamiento. En pilotes que trabajan por
punta el plano neutro se puede suponer en la punta. La NSR-10 (H.4.4.2) pide
tenerla en cuenta en los asentamientos.

#### Capacidad admisible (NSR-10)

$$Q_{adm} = \frac{Q_p}{FS_{punta}} + \frac{Q_s}{FS_{fuste}} - Q_n$$

| Condición | FS punta (Tabla H.4.7-1) | FS fuste (H.4.7.2 y Tabla H.2.4-1) |
|---|---|---|
| CM + CV normal | 3.0 | 1.50 |
| CM + CV máxima | 2.5 | 1.25 |
| CM + CV normal + sismo seudoestático | 1.5 | 1.10 |

Con pruebas de carga suficientes los factores se pueden reducir, sin bajar
del 80 % (H.4.7.3). Un pilote no se cuenta a tracción si no se diseñó para
ello, y la capacidad de un grupo es la menor entre la suma de los pilotes, la
del bloque de suelo que los envuelve y la de los subgrupos (H.4.4.1). Este
módulo revisa un pilote individual.

#### Correlaciones con el SPT (comparación)

- Punta: $q_p = 0.4\,p_aN_{60}\,L/D \le 4\,p_aN_{60}$ (Meyerhof) o
  $q_p = 19.7\,p_aN_{60}^{0.36}$ (Briaud), con $N_{60}$ promedio desde unos 10D
  arriba hasta 5D debajo de la punta.
- Fricción: $f = 0.02\,p_aN_{60}$ (hincado de alto desplazamiento) o
  $0.01\,p_aN_{60}$ (bajo desplazamiento), y $f = 0.224\,p_aN_{60}^{0.29}$
  (Briaud), con el $N_{60}$ promedio del fuste. Son correlaciones para pilotes
  hincados en arena.

#### Validación

Reproduce los ejemplos resueltos de Das de punta (Meyerhof y Vesić en arena y
en arcilla, SPT) y de fricción (arena con profundidad crítica; arcilla con
alfa, lambda y beta). En el ejemplo de Vesić en arena el libro usa un
$\sigma'_o$ que no sale de su propia fórmula; la aplicación usa la fórmula.

Referencia: Das, *Principles of Foundation Engineering*, edición SI,
capítulo 11 (pilotes); los números de tablas son los de esa edición.
