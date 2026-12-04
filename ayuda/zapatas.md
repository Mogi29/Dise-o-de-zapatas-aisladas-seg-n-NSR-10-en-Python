#### Flujo del diseño

1. **Dimensiones en planta** con las cargas de servicio D + L: la presión
   máxima (con la excentricidad de los momentos) no supera la presión admisible
   efectiva $q_{adm} - \gamma_{prom} D_f$, que descuenta el peso de la zapata y
   del relleno sobre ella.
2. **Presión última** con las combinaciones 1.4D y 1.2D + 1.6L de la NSR-10
   (B.2.4). El punzonamiento, el cortante y la flexión se calculan con la
   distribución real de presiones de cada combinación (uniforme, trapezoidal o
   triangular si hay contacto parcial), integrada sobre la zona de cada
   chequeo; manda la combinación más desfavorable en cada uno.
3. **Altura h**: la menor, en múltiplos de 5 cm, que cumple punzonamiento,
   cortante en una dirección y flexión controlada por tracción.
4. **Refuerzo** en las dos direcciones, con la banda central en zapatas
   rectangulares.
5. Con perfil de suelo, **asentamientos** inmediato y por consolidación.

#### Presión de contacto y excentricidad grande

Con $e_x = M_x/P$ y $e_y = M_y/P$, si la resultante cae en el núcleo central la
distribución es lineal:

$$q_{max,min} = \frac{P}{BL}\left(1 \pm \frac{6e_x}{B} \pm \frac{6e_y}{L}\right)$$

Por defecto se exige $q_{min} \ge 0$. Si en Configuración el contacto mínimo es
menor que 100 %, se acepta que parte de la base se despegue (el suelo no
resiste tracción):

- En una dirección ($e > B/6$), la presión es triangular sobre una longitud
  $3(B/2 - e)$ y $q_{max} = \dfrac{2P}{3L(B/2 - e)}$.
- En dos direcciones se busca numéricamente el plano de presiones que, solo
  en la zona comprimida, equilibra P, $M_x$ y $M_y$ (malla de 60 × 60 celdas).
  Se comprobó con el caso de contacto triangular en una esquina, en el que
  el volumen de presiones es una pirámide y $q_{max} = 6P/(ab)$.

La zapata debe cumplir $q_{max} \le q_{ef}$ y tener en contacto al menos el
porcentaje elegido del área (criterio del diseñador). La presión última de
las combinaciones mayoradas también se calcula sin tracción.

#### Punzonamiento (C.11.11.2.1)

Sección crítica a d/2 de la cara de la columna, de perímetro $b_0$. Con
$\beta$ la relación de lados de la columna y $\alpha_s$ = 40, 30 o 20 (columna
interior, de borde o esquinera), $V_c$ es el menor de:

$$0.17\left(1 + \frac{2}{\beta}\right)\lambda\sqrt{f'_c}\,b_0 d \qquad 0.083\left(\frac{\alpha_s d}{b_0} + 2\right)\lambda\sqrt{f'_c}\,b_0 d \qquad 0.33\,\lambda\sqrt{f'_c}\,b_0 d$$

y se exige $V_u \le \phi V_c$ con $\phi = 0.75$.

**Con momentos (C.11.11.7).** Parte del momento de la columna se transfiere a
la zapata por excentricidad del cortante. Con $b_1$ el lado de la sección
crítica en la dirección del momento y $b_2$ el otro:

$$\gamma_f = \frac{1}{1 + \frac{2}{3}\sqrt{b_1/b_2}} \;\text{(Ec. C.13-1)}, \qquad \gamma_v = 1 - \gamma_f \;\text{(Ec. C.11-37)}$$

$$v_u = \frac{V_u}{b_0 d} + \frac{\gamma_{vx} M_{ux}\,b_1/2}{J_{cx}} + \frac{\gamma_{vy} M_{uy}\,b_2/2}{J_{cy}} \le \phi v_n = \frac{\phi V_c}{b_0 d} \;\text{(Ec. C.11-38)}$$

con $J_c = d b_1^3/6 + b_1 d^3/6 + d\,b_2 b_1^2/2$. Se usa el momento completo de
la columna en cada combinación (conservador) y los dos momentos se suman en
la esquina más esforzada.

#### Cortante en una dirección (C.11.2.1.1)

Sección a d de la cara de la columna: $V_c = 0.17\,\lambda\sqrt{f'_c}\,b\,d$.

#### Flexión

Momento en la cara de la columna como voladizo con la presión última. El
acero sale del bloque de Whitney con $\phi = 0.90$, verificando que la
deformación del acero sea al menos 0.005 (sección controlada por tracción). La
cuantía mínima sobre b h es 0.0020 con fy de 280 o 350 MPa, 0.0018 con fy = 420 MPa
y 0.0018 × 420/fy (no menos de 0.0014) con fy mayor (C.7.12.2.1 y C.10.5.4), y la
separación máxima es el menor de 3h y 450 mm.

#### Banda central (C.15.4.4.2)

En zapatas rectangulares, del acero paralelo al lado corto se coloca la
fracción $2/(\beta + 1)$ en una banda centrada de ancho igual al lado corto
($\beta$ = lado largo / lado corto).

#### Recubrimiento

7.5 cm, concreto colocado contra el suelo (C.7.7.1).
