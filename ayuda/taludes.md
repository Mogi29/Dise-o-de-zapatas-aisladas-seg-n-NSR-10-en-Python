Análisis de equilibrio límite con **superficies de falla circulares** y el
**método de dovelas**: la masa sobre el círculo se divide en dovelas verticales
de ancho b, cada una con peso W, ángulo de la base $\alpha$, longitud de la
base l y presión de poros u en la base.

#### Fellenius (método ordinario)

$$FS = \frac{\sum \left[c\,l + (W\cos\alpha - u\,l)\tan\phi\right]}{\sum W\sin\alpha}$$

Ignora las fuerzas entre dovelas; suele dar valores conservadores.

#### Bishop simplificado

$$FS = \frac{\sum \dfrac{c\,b + (W - u\,b)\tan\phi}{m_\alpha}}{\sum W\sin\alpha} \qquad m_\alpha = \cos\alpha + \frac{\sin\alpha\tan\phi}{FS}$$

Como FS aparece a los dos lados, se itera desde el valor de Fellenius. En las
dovelas del pie con la base muy inclinada hacia arriba, $m_\alpha$ tiende a cero
y pierde sentido físico; se limita a 0.2. Con $\phi = 0$ los dos métodos coinciden.

#### Búsqueda del círculo crítico

Malla de centros sobre el talud, refinada dos veces alrededor del mejor
centro. Para cada centro se prueban círculos que pasan por el pie y por puntos
bajo el pie, lo que genera círculos de pie, de cara y de base. Se reporta el de
menor FS.

#### Factores de seguridad mínimos (NSR-10, Tabla H.2.4-1)

| Condición | Diseño | Construcción |
|---|---|---|
| Estática con agua subterránea normal | 1.50 | 1.25 |
| Seudoestática con coeficiente sísmico de diseño | 1.05 | 1.00 |

#### Limitaciones del módulo

- Nivel freático horizontal a la altura del pie o más abajo (no se modela el
  flujo dentro del talud).
- Sin sobrecargas ni sismo por ahora.
- Validado contra el número de estabilidad de Taylor ($\phi = 0$) y contra el
  talud infinito en arena seca.

Referencia: Das, capítulo de estabilidad de taludes.
