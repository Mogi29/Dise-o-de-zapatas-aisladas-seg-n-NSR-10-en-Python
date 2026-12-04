Verificación de la **estabilidad externa** de muros en voladizo (concreto
reforzado) y de gravedad (concreto simple o ciclópeo), por metro de muro. El
origen está en la esquina inferior de la puntera y los momentos se toman
respecto a ese punto.

#### Empuje de tierras

- **Muro en voladizo**: empuje activo de Rankine sobre el **trasdós virtual**,
  el plano vertical que pasa por el extremo del talón, de altura
  $H' = H + L_{talón}\tan\alpha$, inclinado $\alpha$ (paralelo al relleno). El
  suelo sobre el talón se mueve con el muro y su peso es estabilizante.
- **Muro de gravedad**: empuje activo de Coulomb sobre la cara trasera
  prolongada hasta la base ($H' = H$), con fricción muro-relleno $\delta$ (por
  defecto $2\phi/3$) e inclinado $\delta + \theta$ sobre la horizontal. No se
  cuenta el suelo sobre la cara trasera ni sobre el talón.

$P_a = \tfrac{1}{2}\gamma H'^2 K_a$ actúa a $H'/3$. Una sobrecarga q sobre el
relleno agrega $K_a\,q\,H'\cos\theta\cos\alpha/\cos(\theta - \alpha)$ a $H'/2$.
El coeficiente $K_a$ se puede imponer (por ejemplo, el del estudio de suelos).

Una **sobrecarga en franja** de intensidad q, ancho $a'$ y a una distancia $b'$
del plano del empuje produce, por elasticidad y duplicada para un suelo que
cede (Das, Ec. 7.33):

$$\sigma(z) = \frac{2q}{\pi}\left(\beta - \operatorname{sen}\beta\,\cos 2\alpha\right)$$

donde $\beta$ es el ángulo con que se ve la franja desde la profundidad z y
$\alpha$ el ángulo de su bisectriz con la vertical. La fuerza total y su
posición salen de Jarquio (1981): es una fuerza horizontal que se suma al
empuje activo, sin peso sobre el muro. En la pantalla del voladizo, $b'$ se
mide desde su cara trasera (se suma la longitud del talón).

#### Sismo seudoestático

Incremento de Mononobe-Okabe $\Delta P_{AE} = \tfrac{1}{2}\gamma H'^2[(1 - k_v)K_{AE} - K_a]$
a $0.6H'$, más la inercia $k_h W$ del muro y del suelo sobre el talón en sus
centroides; los pesos se multiplican por $(1 - k_v)$. La NSR-10 (H.6.8) remite
a H.5.2.5 para el coeficiente sísmico: con la aceleración máxima del terreno
$a_{max}$, el mínimo admitido para suelos sin análisis de amplificación es
$k_{ST} = 0.80\,a_{max}$ (Tabla H.5.2-1).

#### Verificaciones

- **Volcamiento**: $FS = \sum M_R / \sum M_o$. La componente vertical del
  empuje es estabilizante.
- **Deslizamiento**: $FS = [\sum V\tan(k_1\phi_2) + B\,k_2\,c_2] / \sum F_h$, con
  $k_1 = k_2 = 2/3$ por defecto. La NSR-10 (H.6.7 b) exige garantizarlo **sin el
  empuje pasivo** frente a la puntera; el valor con pasivo
  $P_p = \tfrac{1}{2}K_p\gamma_2 D^2 + 2c_2\sqrt{K_p}\,D$ es solo informativo.
- **Excentricidad**: $e = B/2 - (\sum M_R - \sum M_o)/\sum V$. Si $e \le B/6$ la
  presión es trapezoidal, $q = (V/B)(1 \pm 6e/B)$; si no, triangular con
  $q_{max} = 2V / [3(B/2 - e)]$.
- **Capacidad portante**: ecuación de Meyerhof para cimentación corrida con
  $B' = B - 2e$, $q = \gamma_2 D$, factores de profundidad con $D/B'$ y de
  inclinación con $\psi = \arctan(\sum F_h / \sum V)$; $FS = q_u / q_{max}$.

La sobrecarga sobre el talón no se cuenta como fuerza estabilizante (puede no
estar presente) pero sí en la capacidad portante. El suelo sobre la puntera no
se cuenta (conservador).

#### Factores de seguridad mínimos (NSR-10)

| Verificación | Estático | Sismo seudoestático |
|---|---|---|
| Deslizamiento | 1.60 | 1.05 |
| Volcamiento: momento resistente / actuante | 3.00 | 2.00 |
| Volcamiento: excentricidad e/B | 1/6 | 1/4 |
| Capacidad portante (Tabla H.4.7-1) | 3.0 | 1.5 |

Deslizamiento y volcamiento: Tabla H.6.9-1. Además, la base debe desplantarse
al menos 1 m bajo el terreno frente al muro (H.6.7 a) y el muro debe tener
filtros y drenajes detrás (H.6.5); por eso el relleno se supone drenado, sin
presión de agua. La estabilidad general del conjunto muro-terreno se revisa
aparte, con el módulo de taludes.

#### Validación

Reproduce los ejemplos resueltos de Das de un muro en voladizo con relleno
inclinado y de un muro de gravedad con Coulomb (diferencias menores que 0.5 %).

Referencia: Das, *Principios de ingeniería de cimentaciones*, capítulo de muros
de contención.
