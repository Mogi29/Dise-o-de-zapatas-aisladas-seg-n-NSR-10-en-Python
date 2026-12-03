#### Dado sobre pilotes (NSR-10 C.15)

El dado se diseña como una zapata que, en vez de la presión del suelo, recibe
las reacciones concentradas de los pilotes; la reacción de cada pilote actúa
en su centro (C.15.2.3). Las reacciones mayoradas salen de 1.4D y de
1.2D + 1.6L con el reparto del dado rígido y, como es usual, solo con las
cargas de la columna.

Dimensiones en planta: $B = (n_1 - 1)\,s + 2\,b$ y $L = (n_2 - 1)\,s + 2\,b$,
donde $b$ es el borde, la distancia del centro de los pilotes exteriores al
borde del dado. Debe dejar al menos 75 mm de concreto por fuera del pilote
(C.7.7.1). La aplicación busca la menor altura $h$, en pasos de 5 cm, que
cumple:

- **Altura mínima** (C.15.7): 300 mm sobre el refuerzo inferior en zapatas
  apoyadas sobre pilotes.
- **Punzonamiento de la columna** (C.11.11.2.1), con la sección crítica a
  $d/2$ de sus caras y $\alpha_s = 40$.
- **Punzonamiento del pilote** más exigido: la sección a $d/2$ de un cuadrado
  con la misma área del pilote, recortada por los bordes del dado. El pilote
  queda interior, de borde o de esquina, con $\alpha_s$ = 40, 30 o 20.
- **Cortante en una dirección** (C.11.2.1.1), en una sección a $d$ de la cara
  de la columna, en cada dirección.
- **Flexión** en la cara de la columna con el momento de los pilotes que
  quedan por fuera, en sección controlada por tracción.

**Qué parte de cada reacción produce cortante** (C.15.5.4): el pilote cuenta
completo si su centro está a $d_p/2$ o más por fuera de la sección, nada si
está a $d_p/2$ o más por dentro, y en proporción lineal en medio:

$$\text{fracción} = \frac{1}{2} + \frac{\text{distancia del centro a la sección (positiva hacia afuera)}}{d_p}, \qquad 0 \le \text{fracción} \le 1$$

**Pilotes cerca de la columna** (C.15.5.3): si el centro de algún pilote está
a menos de dos veces la altura entre la cara superior del dado y la cabeza de
los pilotes, medida desde el eje de la columna, el dado se diseña con el
modelo puntal-tensor del Apéndice C-A o con C.11.11 y C.15.5.4. La aplicación usa siempre la segunda opción, que la norma
acepta para cualquier dado, y lo avisa.

**Refuerzo inferior**: barras que cumplen el $A_s$ de flexión y el mínimo
0.0018 $b\,h$ con su separación máxima; en dados rectangulares, las barras de
la luz corta se concentran en la banda central (C.15.4.4.2). El despiece
ancla las barras rectas o con gancho, como en las zapatas. El refuerzo
longitudinal del pilote se ancla en el dado con la longitud de desarrollo a
tracción (C.15.11.2): la aplicación revisa que quepa recto o con gancho en la
altura disponible.

Pendiente: la transferencia de fuerzas en la base de la columna (C.15.8).

#### Diseño estructural del pilote (C.15.11)

Esfuerzos axiales máximos, con el área bruta $A_g$ y el $f'_c$ del pilote:

| Ecuación | Combinación | Máximo |
|---|---|---|
| C.15-2 | $D + L$ | $0.25\,f'_c A_g$ |
| C.15-3 | $1.2D + 1.6L$ | $0.35\,f'_c A_g$ |
| C.15-4 | $D + L + 0.7E$ | $0.33\,f'_c A_g$ |
| C.15-5 | $1.2D + 1.0L + 1.0E$ | $0.35\,f'_c A_g$ |

Si el sismo levanta el pilote, el acero toma la tracción,
$-1.0D + E \le 0.9\,f_y A_{st}$ (C.15-6), y el pilote se arma en toda su
longitud.

Refuerzo mínimo de los pilotes vaciados en sitio (Tabla C.15.11-1):

| Requisito | DMI | DMO y DES |
|---|---|---|
| $f'_c$ mínimo | 17.5 MPa | 17.5 MPa |
| Cuantía longitudinal mínima | 0.0025 | 0.005 |
| Número mínimo de barras | 4 | 4 |
| Longitud del refuerzo | tercio superior, no menos de 4 m | mitad superior, no menos de 6 m |
| Estribos | No. 2 ($D \le$ 500 mm) o No. 3 | No. 3 ($D \le$ 750 mm) o No. 4 |
| Separación de estribos | 100 mm en los 600 mm superiores y 16 $d_b$ en el resto | 75 mm en los 1.20 m superiores y 16 $d_b$ en el resto |

Pilotes prefabricados de concreto reforzado (C.15.11.5.4): cuantía de 0.01 en
toda la longitud, estribos No. 2 cada 100 mm en los 600 mm superiores y cada
16 $d_b$ en el resto, y $f'_c$ de al menos 21 MPa antes de hincarlos. En DES
llevan una espiral con cuantía de al menos 0.006 en vez de estribos. En DES el
pilote necesita además refuerzo de confinamiento en los $5D$ superiores, y no
menos de 1.8 m bajo el dado (C.21.12.4.4).

La aplicación escoge la barra más pequeña (de la No. 5 a la No. 8) que da la
cuantía, con al menos 4 barras (múltiplo de 4 en secciones cuadradas) y una
separación libre de al menos 1.5 $d_b$ y 40 mm (C.7.6.3). Como referencia
muestra la resistencia axial máxima de una columna corta con estribos
(C.10.3.6.2, Ec. C.10-2):

$$\phi P_{n,max} = 0.75\,\phi\left[0.85\,f'_c\,(A_g - A_{st}) + f_y A_{st}\right], \qquad \phi = 0.65$$

La flexión por cargas laterales o sismo (C.15.11.4) se diseña aparte con los
momentos del análisis de carga lateral (página de pilotes).
