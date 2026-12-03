#### Coeficientes de presión lateral

- **Reposo** (Jaky; Mayne y Kulhawy para suelos sobreconsolidados):
  $K_0 = (1 - \sin\phi)\,OCR^{\sin\phi}$.
- **Rankine**, relleno horizontal y muro vertical sin fricción:
  $K_a = \tan^2(45 - \phi/2)$, $K_p = \tan^2(45 + \phi/2)$.
- **Rankine con relleno inclinado** un ángulo $\alpha$ (el empuje es paralelo
  al relleno):

$$K_a = \cos\alpha\,\frac{\cos\alpha - \sqrt{\cos^2\alpha - \cos^2\phi}}{\cos\alpha + \sqrt{\cos^2\alpha - \cos^2\phi}}$$

- **Coulomb**, con fricción muro-suelo $\delta$, cara trasera inclinada
  $\theta$ respecto a la vertical y relleno inclinado $\alpha$:

$$K_a = \frac{\cos^2(\phi - \theta)}{\cos^2\theta\,\cos(\delta + \theta)\left[1 + \sqrt{\dfrac{\sin(\phi + \delta)\,\sin(\phi - \alpha)}{\cos(\delta + \theta)\,\cos(\theta - \alpha)}}\right]^2}$$

#### Sismo: Mononobe-Okabe

Con los coeficientes sísmicos $k_h$ y $k_v$ y $\psi = \arctan[k_h / (1 - k_v)]$:

$$K_{AE} = \frac{\cos^2(\phi - \theta - \psi)}{\cos\psi\,\cos^2\theta\,\cos(\delta + \theta + \psi)\left[1 + \sqrt{\dfrac{\sin(\phi + \delta)\,\sin(\phi - \alpha - \psi)}{\cos(\delta + \theta + \psi)\,\cos(\theta - \alpha)}}\right]^2}$$

$$P_{AE} = \tfrac{1}{2}\,\gamma\,H^2\,(1 - k_v)\,K_{AE}$$

El incremento sísmico $\Delta P_{AE} = P_{AE} - P_a$ se aplica a 0.6 H sobre la
base (Seed y Whitman, como lo presenta Das) y el empuje estático a H/3. Con
$k_h = k_v = 0$ la fórmula se reduce a la de Coulomb. Requiere
$\phi - \alpha - \psi \ge 0$; si no, la cuña no es estable con ese sismo.

Para el coeficiente sísmico, la NSR-10 (H.5.2.5) usa la aceleración máxima
del terreno $a_{max}$ del espectro de diseño (periodo cero) y admite para suelos
$k_{ST}/a_{max} \ge 0.80$ sin análisis de amplificación (Tabla H.5.2-1).

#### Diagrama de presiones sobre un perfil

En cada profundidad (muro vertical, relleno horizontal, coeficientes de Rankine
de cada estrato):

$$\sigma'_h = K\,(\sigma'_v + q_s) \mp 2c\sqrt{K} \qquad p = \sigma'_h + u$$

con signo menos en el estado activo (sin tracción: $\sigma'_h \ge 0$) y más en
el pasivo. El empuje y su punto de aplicación se obtienen integrando el
diagrama; el empuje del agua se suma aparte.

Referencia: Das, *Principios de ingeniería de cimentaciones*, capítulo de
presión lateral de tierras.
