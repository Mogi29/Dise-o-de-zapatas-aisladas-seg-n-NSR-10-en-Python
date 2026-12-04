### Pantallas (tablestacas) en arena

Pantalla delgada hincada en arena ($c' = 0$), con el mismo $\phi'$ arriba y
abajo del fondo de la excavación. Las presiones son las de Rankine:
$K_a = \tan^2(45 - \phi/2)$ y $K_p = \tan^2(45 + \phi/2)/FS$. El nivel
freático está a $L_1$ bajo la corona y a la misma altura a los dos lados, así
que la presión del agua se cancela; $L_2$ es la altura entre el nivel freático
y el fondo de la excavación. Sin nivel freático, $L_2 = 0$ y debajo del fondo
se usa $\gamma$ en lugar de $\gamma'$. El método es el del diagrama de presión
neta de Das (*Principles of Foundation Engineering*, cap. 9).

#### Diagrama de presión neta

$$\sigma'_1 = \gamma L_1 K_a \qquad \sigma'_2 = (\gamma L_1 + \gamma' L_2) K_a \qquad L_3 = \frac{\sigma'_2}{\gamma'(K_p - K_a)}$$

Bajo el fondo, la presión neta baja con pendiente $\gamma'(K_p - K_a)$ y se
anula a $L_3$. $P$ es el área del diagrama hasta ese punto y $\bar z$ su brazo.

#### En voladizo

La pantalla gira alrededor de un punto cerca de la punta; bajo ese punto el
pasivo actúa del lado del relleno. Con el equilibrio de fuerzas y de momentos
respecto a la punta se llega a la ecuación de cuarto grado

$$L_4^4 + A_1 L_4^3 - A_2 L_4^2 - A_3 L_4 - A_4 = 0$$

con $A_1 = \sigma'_5/k$, $A_2 = 8P/k$, $A_3 = 6P(2\bar z k + \sigma'_5)/k^2$,
$A_4 = P(6\bar z\sigma'_5 + 4P)/k^2$, $k = \gamma'(K_p - K_a)$ y
$\sigma'_5 = (\gamma L_1 + \gamma' L_2)K_p + \gamma' L_3 (K_p - K_a)$.

#### Anclada, soporte libre

La punta no tiene empotramiento: la pantalla se apoya en el ancla y en el
pasivo. Momentos respecto al ancla (a $l_1$ de la corona, $l_2 = L_1 - l_1$):

$$L_4^3 + 1.5 L_4^2 (l_2 + L_2 + L_3) - \frac{3P\left[(L_1 + L_2 + L_3) - (\bar z + l_1)\right]}{k} = 0$$

y la fuerza en el ancla por metro es $F = P - \tfrac{1}{2} k L_4^2$.

#### Profundidad y momento

La profundidad teórica es $D = L_3 + L_4$. Para construir se aumenta (Das: 20
a 30 % en voladizo, 30 a 40 % anclada) o se aplica desde el principio un
factor de seguridad de 1.5 a 2 sobre $K_p$. El momento máximo se obtiene
integrando el diagrama (con la fuerza del ancla) y el módulo de sección
requerido es $S = M_{max}/\sigma_{adm}$.

La NSR-10 no fija un método para tablestacas. Falta revisar la estabilidad
general, el sifonamiento del fondo y el diseño del ancla, que este módulo no
hace.
