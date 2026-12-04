Un grupo de pilotes unidos por un dado no resiste necesariamente la suma de
los pilotes aislados: los bulbos de esfuerzo se traslapan y el suelo que
queda entre los pilotes puede fallar con ellos como un solo bloque.

#### Geometría

$n_1 \times n_2$ pilotes iguales de diámetro (o lado) $D$, con la misma
separación $s$ entre centros en las dos direcciones. El bloque que los
envuelve mide

$$L_g = (n_1 - 1)\,s + D, \qquad B_g = (n_2 - 1)\,s + D$$

(la aplicación llama $L_g$ al lado mayor y $B_g$ al menor). Das recomienda
una separación mínima de $2.5D$ en la práctica; lo usual es de $3$ a $3.5D$.

#### Capacidad del grupo (NSR-10 H.4.4.1 b)

La carga de falla del grupo es la menor de:

1. la suma de las capacidades de los pilotes individuales, $n\,Q_u$;
2. la capacidad del bloque de suelo que envuelve los pilotes;
3. la suma de las capacidades de los subgrupos en que se pueda dividir la
   cimentación, con la reducción por eficiencia. La aplicación la aplica al
   grupo completo: $\eta\,n\,Q_u$, con $\eta \le 1$.

Cada criterio se lleva a admisible con los factores de seguridad de H.4.7: la
punta, o la base del bloque, con el de la Tabla H.4.7-1, y la fricción con el
de la Tabla H.2.4-1.

#### Eficiencia

$\eta = Q_{g(u)} / \sum Q_u$. Expresiones de Das (Tabla 11.17), con
$\theta = \tan^{-1}(D/s)$ en grados:

- Converse-Labarre:
  $\eta = 1 - \left[\dfrac{(n_1 - 1)\,n_2 + (n_2 - 1)\,n_1}{90\,n_1 n_2}\right]\theta$
- Los Angeles:
  $\eta = 1 - \dfrac{D}{\pi s\,n_1 n_2}\left[n_1(n_2 - 1) + n_2(n_1 - 1) + \sqrt{2}\,(n_1 - 1)(n_2 - 1)\right]$
- Seiler y Keeney, con $s$ en pies:
  $\eta = 1 - \left[\dfrac{11\,s}{7\,(s^2 - 1)}\right]\left[\dfrac{n_1 + n_2 - 2}{n_1 + n_2 - 1}\right] + \dfrac{0.3}{n_1 + n_2}$
- Bloque simplificado (Ec. 11.118), con $p$ el perímetro del pilote:
  $\eta = \dfrac{2\,(n_1 + n_2 - 2)\,s + 4D}{p\,n_1 n_2}$

Son fórmulas para pilotes de fricción y dan valores muy distintos entre sí.
En arenas sueltas a medias la eficiencia real puede pasar de 1, y en pilotes
de punta sobre roca la capacidad del grupo es la suma de los pilotes si
$s \ge D + 300$ mm. Para esos casos está la opción "sin reducción".

#### Bloque de suelo

$$Q_{bloque} = L_g B_g\,q_{base} + 2\,(L_g + B_g)\sum f\,\Delta L$$

- En arcilla ($\phi = 0$) la falla en el perímetro es de suelo contra suelo,
  con $f = c_u$, y la base resiste $q_{base} = c_u N_c^*$. $N_c^*$ sale de la
  Figura 11.41 de Das (de 5.2 a 9) en función de $L/B_g$ y de $L_g/B_g$; aquí
  $L$ es la profundidad de la base del bloque bajo la superficie.
- En suelos con fricción se usan la fricción unitaria y la resistencia unitaria
  de punta del pilote individual, como en el bloque simplificado de Das.

Los tramos con fricción negativa no se cuentan.

#### Reparto de la carga con el dado rígido

La NSR-10 (H.4.4.1) reparte las cargas excéntricas según la teoría de la
elasticidad. Con un dado rígido:

$$P_i = \frac{P}{n} + \frac{M_x\,x_i}{\sum x^2} + \frac{M_y\,y_i}{\sum y^2}$$

con $x_i$ e $y_i$ medidos desde el centro del grupo; $M_x$ produce
excentricidad en $x$, como en las zapatas. En la revisión geotécnica $P$
incluye el peso del dado y del relleno sobre él, y la carga del pilote más
cargado se compara con la capacidad admisible por pilote, $Q_{adm,grupo}/n$.
Un pilote en tracción no cuenta como apoyo a menos que se diseñe para ello.

#### Fricción negativa

La carga de arrastre del grupo se toma como $n\,Q_n$, la suma de los pilotes,
y se descuenta de la capacidad admisible. Es conservador: en realidad la
limita el peso del suelo encerrado por el grupo.

#### Asentamiento elástico

- Vesić (Das, Ec. 11.122): $s_g = \sqrt{B_g/D}\;s_e$, con $s_e$ el
  asentamiento de un pilote aislado con la carga media de servicio.
- Meyerhof, con el SPT en arenas (Ec. 11.123 a 11.125):
  $s_g\,[\text{mm}] = \dfrac{0.96\,q\,\sqrt{B_g}\,I}{N_{60}}$, con
  $q = Q_g/(L_g B_g)$ en kPa, $B_g$ en m e $I = 1 - L/(8B_g) \ge 0.5$.
- Con el CPT (Ec. 11.126): $s_g = \dfrac{q\,B_g\,I}{2\,q_c}$.

La aplicación toma el mayor de los que se calculen.

#### Consolidación (Das, 11.23)

La carga neta del grupo (la de servicio menos el peso efectivo del suelo
excavado para el dado) se aplica a $2L/3$ bajo la cabeza de los pilotes y se
reparte 2:1:

$$\Delta\sigma' = \frac{Q_g}{(B_g + z)(L_g + z)}$$

con $z$ medido desde ese nivel. Cada estrato con $C_c$ por debajo aporta

$$s_c = \frac{C_c\,H}{1 + e_0}\log\frac{\sigma'_0 + \Delta\sigma'}{\sigma'_0}$$

si es normalmente consolidado, y con $C_r$ hasta $\sigma'_p = \text{OCR}\,\sigma'_0$
si está preconsolidado. Das evalúa cada estrato en su punto medio; la
aplicación puede dividirlo en subcapas, lo que en estratos gruesos cerca de la
carga da un asentamiento mayor.

#### Asentamiento total (NSR-10 H.4.8.4 y H.4.9)

El total es la suma del inmediato (elástico) y del de consolidación. La NSR-10
(H.4.9.2) limita el asentamiento total calculado a 20 años a 300 mm en
construcciones aisladas y a 150 mm entre medianeros. Los diferenciales se
limitan con la Tabla H.4.9-1, en función de la distancia $\ell$ entre apoyos
(por ejemplo, $\ell/300$ en pórticos de concreto sin acabados que se dañen con
asentamientos pequeños), y suelen exigir un total bastante menor.

#### Validación

Reproduce los ejemplos de Das de un grupo en arcilla (suma de pilotes y
bloque), de asentamiento elástico de Vesić y de consolidación de un grupo, y
las eficiencias de la Tabla 11.17 calculadas a mano.

#### Método de resortes

El cuadro **Método de resortes** analiza el dado rígido en el plano x-z con los
pilotes como vigas sobre resortes de Winkler ($k = n_h z$) y un resorte axial
$k_v = Q/s_e$, con el asentamiento elástico del pilote bajo su carga de
servicio. De la viga se obtiene la rigidez de la cabeza para el desplazamiento
y el giro; el dado tiene tres grados de libertad (desplazamiento horizontal u,
asentamiento w y giro). Con la unión **empotrada**, el giro del dado dobla los
pilotes y sus momentos en la cabeza toman parte del momento del dado; con la
unión **articulada**, sin carga horizontal, el reparto axial es el del dado
rígido. Para cada pilote se dan N, H y M en la cabeza y el momento máximo a lo
largo del fuste.

Referencia: Das, *Principles of Foundation Engineering*, edición SI,
capítulo 11 (pilotes).
