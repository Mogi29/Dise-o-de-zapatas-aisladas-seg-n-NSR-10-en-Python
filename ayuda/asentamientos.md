#### Incremento de esfuerzo bajo la zapata

**Boussinesq integrado (Newmark).** Bajo la esquina de un rectángulo de lados
$mz \times nz$ con carga uniforme q, $\Delta\sigma = q\,I$ con

$$I = \frac{1}{4\pi}\left[\frac{2mn\sqrt{V}}{V + m^2n^2}\,\frac{V + 1}{V} + \operatorname{atan2}\!\left(2mn\sqrt{V},\; V - m^2n^2\right)\right], \qquad V = m^2 + n^2 + 1$$

Para cualquier punto se suman cuatro rectángulos con signo (superposición).

**Método 2:1.** La carga se reparte en un área $(B + z)(L + z)$.

#### Asentamiento inmediato en arenas (Schmertmann, 1978)

$$S_e = C_1\,C_2\,\Delta q \sum \frac{I_z}{E}\,\Delta z$$

- $\Delta q$: presión neta en la base.
- $C_1 = 1 - 0.5\,\sigma'_v(D_f)/\Delta q \ge 0.5$ (empotramiento).
- $C_2 = 1 + 0.2\log_{10}(t / 0.1)$, con t en años (fluencia).
- Diagrama de $I_z$: en zapata cuadrada vale 0.1 en la base, tiene el pico a
  B/2 y se anula a 2B; en zapata corrida vale 0.2, tiene el pico a B y se anula
  a 4B; entre ambos se interpola con L/B. El pico es
  $I_{zp} = 0.5 + 0.1\sqrt{\Delta q / \sigma'_{vp}}$.

#### Consolidación primaria (Terzaghi)

Con $\sigma'_p = OCR\,\sigma'_0$ y $\sigma'_f = \sigma'_0 + \Delta\sigma$, para una capa de espesor H:

$$S = \frac{C_c H}{1 + e_0}\log\frac{\sigma'_f}{\sigma'_0} \quad \text{(normalmente consolidada)}$$

$$S = \frac{C_r H}{1 + e_0}\log\frac{\sigma'_p}{\sigma'_0} + \frac{C_c H}{1 + e_0}\log\frac{\sigma'_f}{\sigma'_p} \quad \text{(sobreconsolidada, si } \sigma'_f > \sigma'_p\text{)}$$

Cada estrato con Cc se divide en subcapas y el incremento se calcula bajo el
centro de la zapata.

**Zona de influencia.** En la configuración se puede limitar la profundidad
que cuenta: la consolidación se suma solo hasta la primera subcapa donde
$\Delta\sigma < f\,\sigma'_0$ (es usual f = 0.10 o 0.20). Más abajo el
incremento es pequeño frente al esfuerzo inicial. Con f = 0 se integra todo
el perfil.

#### Tiempo de consolidación

$t = T_v H_{dr}^2 / c_v$, con $T_v = (\pi/4)U^2$ para $U \le 0.6$ y
$T_v = 1.781 - 0.933\log_{10}(100(1 - U))$ para $U > 0.6$.

**Curva de asentamiento en el tiempo.** Cada estrato compresible consolida por
separado con su $c_v$ y su espesor bajo la base H: $H_{dr} = H/2$ si drena por
ambas caras (arena arriba y abajo) y $H_{dr} = H$ si la base es impermeable. A
los t años, $T_v = c_v t / H_{dr}^2$, U sale de la serie exacta de Terzaghi y

$$S(t) = S_e + \sum U_i(t)\,S_{c,i}$$

El asentamiento inmediato se toma completo desde el inicio. No se incluye la
consolidación secundaria.

#### Profundidad de influencia

En la página se dibuja el incremento bajo el centro junto con $0.1\,\sigma'_v$:
por debajo del cruce, los estratos aportan poco al asentamiento.

Referencia: Das, capítulos de esfuerzos en una masa de suelo, asentamientos y
consolidación.
