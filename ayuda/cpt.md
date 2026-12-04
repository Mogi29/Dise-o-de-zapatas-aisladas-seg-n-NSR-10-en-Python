#### Medidas del ensayo

El cono se hinca a velocidad constante (2 cm/s) y mide la resistencia de punta
$q_c$, la fricción en el manguito $f_s$ y, en el piezocono (CPTu), la presión
de poros detrás de la punta $u_2$. La resistencia de punta se corrige por el
efecto del agua sobre el hombro del cono:

$$q_t = q_c + u_2\,(1 - a)$$

con a, la relación de áreas del cono (0.70 a 0.85, la da el fabricante).

#### Parámetros normalizados (Robertson, 2009)

$$F_r = \frac{f_s}{q_t - \sigma_{v0}}\,100\,\%, \qquad B_q = \frac{u_2 - u_0}{q_t - \sigma_{v0}}$$

$$Q_{tn} = \frac{q_t - \sigma_{v0}}{p_a}\left(\frac{p_a}{\sigma'_{v0}}\right)^n, \qquad n = 0.381\,I_c + 0.05\,\frac{\sigma'_{v0}}{p_a} - 0.15 \le 1$$

$$I_c = \sqrt{(3.47 - \log Q_{tn})^2 + (\log F_r + 1.22)^2}$$

Como n depende de $I_c$ y $I_c$ de n, se itera desde n = 1 hasta que n no
cambia. $p_a$ = 100 kPa; $\sigma_{v0}$, $u_0$ y $\sigma'_{v0}$ salen del perfil
de suelo y del nivel freático.

#### Clasificación por comportamiento (SBTn)

| Zona | Ic | Comportamiento |
|---|---|---|
| 7 | < 1.31 | Arena con grava a arena densa |
| 6 | 1.31 a 2.05 | Arena limpia a arena limosa |
| 5 | 2.05 a 2.60 | Mezcla de arena |
| 4 | 2.60 a 2.95 | Mezcla de limo |
| 3 | 2.95 a 3.60 | Arcilla |
| 2 | > 3.60 | Suelo orgánico |

Es una clasificación por **comportamiento** mecánico, no por granulometría:
no reemplaza la clasificación USCS con muestras. Con $I_c < 2.60$ el suelo se
trata como granular (drenado) y con $I_c \ge 2.60$ como fino (no drenado).

#### Correlaciones

Suelos finos:

$$s_u = \frac{q_t - \sigma_{v0}}{N_{kt}}, \qquad \sigma'_p = k\,(q_t - \sigma_{v0}), \qquad OCR = \sigma'_p / \sigma'_{v0}$$

con $N_{kt}$ de 10 a 20 (14 por defecto) y k de 0.2 a 0.5 (0.33 por defecto).

Suelos granulares:

$$\phi' = 17.6 + 11\log Q_{tn} \quad \text{(Kulhawy y Mayne, 1990)}$$

$$D_r = \sqrt{Q_{tn}/350}, \qquad E' = 0.015\cdot 10^{0.55 I_c + 1.68}\,(q_t - \sigma_{v0})$$

La densidad relativa vale para arenas cuarzosas jóvenes y no cementadas.

Las correlaciones son aproximadas: sirven para prediseño y para contrastar con
ensayos de laboratorio, no para reemplazarlos.

Referencia: Robertson y Cabal, *Guide to Cone Penetration Testing for
Geotechnical Engineering*.

### Perfil de diseño

El cuadro **Perfil de diseño** resume el sondeo en un valor por estrato del
perfil, como se hace al interpretar un sondeo a mano. Se toman las lecturas de
cada estrato: si la mayoría tiene comportamiento granular, se promedian phi (y
E', si el ensayo lo da) con c = 0; si la mayoría es fina, c = su promedio con
phi = 0 (análisis no drenado). Un estrato sin lecturas conserva sus datos. Es
un punto de partida: el promedio no siempre es el valor de diseño adecuado.
