El módulo calcula el factor de seguridad contra la licuación en cada ensayo
SPT con el procedimiento simplificado de Seed e Idriss, en la versión del
NCEER (Youd et al., 2001). Es uno de los métodos determinísticos
reconocidos internacionalmente que pide la NSR-10 en H.7.4.5.

#### Tamizado inicial (NSR-10 H.10.2.2.2)

Se puede suponer que no hay amenaza de licuación si se cumple alguno de
estos criterios (y no ha habido licuación en suelos parecidos):

- El nivel freático está a 15 m o más bajo la superficie, o a 10 m bajo el
  cimiento más profundo, contando con sus ascensos por lluvias.
- Los suelos no cohesivos tienen $(N_1)_{60} \ge 30$ bajo el nivel freático, o
  más de 20 % de arcilla.
- El subsuelo es roca o arcilla dura.

En la tabla de resultados, los ensayos sobre el nivel freático, en estratos
cohesivos ($\phi = 0$ y $c > 0$) o con $(N_1)_{60cs} \ge 30$ no se evalúan. Los
suelos finos de baja plasticidad también pueden sufrir falla cíclica: la
NSR-10 pide revisarlos con el IP, la humedad natural y el límite líquido.

#### Solicitación: relación de esfuerzo cíclico

$$CSR = 0.65\,\frac{a_{max}}{g}\,\frac{\sigma_v}{\sigma'_v}\,r_d$$

con el factor de reducción $r_d$ de Liao y Whitman (1986):

| Profundidad | $r_d$ |
|---|---|
| $z \le 9.15$ m | $1 - 0.00765\,z$ |
| $9.15 < z \le 23$ m | $1.174 - 0.0267\,z$ |
| $23 < z \le 30$ m | $0.744 - 0.008\,z$ |
| $z > 30$ m | 0.5 |

$a_{max}$ es la aceleración máxima en la superficie, de la microzonificación
sísmica o de un estudio de respuesta de sitio (NSR-10 H.7.4.5). Si no los
hay, se suele estimar con $A_a F_a$ (NSR-10 A.2).

#### Resistencia: relación de resistencia cíclica

El número de golpes se corrige a $(N_1)_{60}$ como en el módulo SPT y luego a la
arena limpia equivalente según el contenido de finos FC (porcentaje que pasa
el tamiz No. 200):

$$(N_1)_{60cs} = \alpha + \beta\,(N_1)_{60}$$

| FC | $\alpha$ | $\beta$ |
|---|---|---|
| $\le 5$ % | 0 | 1 |
| entre 5 y 35 % | $e^{1.76 - 190/FC^2}$ | $0.99 + FC^{1.5}/1000$ |
| $\ge 35$ % | 5 | 1.2 |

Para un sismo de magnitud 7.5:

$$CRR_{7.5} = \frac{1}{34 - N} + \frac{N}{135} + \frac{50}{(10N + 45)^2} - \frac{1}{200},
\qquad N = (N_1)_{60cs} < 30$$

Con $(N_1)_{60cs} \ge 30$ la arena es demasiado densa para licuarse.

#### Factor de seguridad

$$FS = \frac{CRR_{7.5}\,MSF\,K_\sigma}{CSR}$$

- Factor de escala por magnitud (Idriss): $MSF = 10^{2.24} / M_w^{2.56}$. Vale 1
  para $M_w = 7.5$ y crece para sismos menores, que tienen menos ciclos.
- Corrección por sobrecarga (Hynes y Olsen): $K_\sigma = (\sigma'_v / p_a)^{f-1}$
  solo cuando $\sigma'_v > p_a$ = 100 kPa, con $f$ = 0.7 a 0.8 para $D_r$ de 40 a
  60 % y 0.6 a 0.7 para $D_r$ de 60 a 80 %.

Un ensayo con FS menor que el FS mínimo de la configuración se considera
licuable. La NSR-10 no fija ese valor; es común usar entre 1.0 y 1.3.

#### Con el CPT (Robertson y Wride, 1998)

En la página del CPT, cuadro Licuación. CSR, MSF y $K_\sigma$ son los mismos;
la resistencia sale de $Q_{tn}$ (normalización de Robertson, 2009) corregida a
arena limpia con el índice $I_c$:

$$Q_{tn,cs} = K_c\,Q_{tn}, \qquad K_c = \begin{cases} 1.0 & I_c \le 1.64 \\ -0.403 I_c^4 + 5.581 I_c^3 - 21.63 I_c^2 + 33.75 I_c - 17.88 & I_c > 1.64 \end{cases}$$

$$CRR_{7.5} = 0.833\,\frac{Q_{tn,cs}}{1000} + 0.05 \;\;(Q_{tn,cs} < 50), \qquad CRR_{7.5} = 93\left(\frac{Q_{tn,cs}}{1000}\right)^3 + 0.08 \;\;(50 \le Q_{tn,cs} < 160)$$

No se evalúan las lecturas sobre el nivel freático, las de comportamiento fino
($I_c > 2.6$) ni las de arena densa ($Q_{tn,cs} \ge 160$). Con $I_c$ entre 2.4
y 2.6, $K_c$ cambia mucho: conviene confirmar con muestras.

#### Limitaciones

- Terreno plano: no incluye el factor $K_\alpha$ de un talud.
- No calcula el asentamiento ni el corrimiento lateral después de la
  licuación; la NSR-10 (H.7.4.5) pide estimarlos si hay suelos licuables.
- La base de datos del método es escasa por debajo de unos 15 a 20 m.

Referencia: Youd, T. L. et al. (2001), "Liquefaction resistance of soils",
Journal of Geotechnical and Geoenvironmental Engineering, 127(10).
