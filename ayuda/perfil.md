El perfil de suelo es una lista de **estratos horizontales** de arriba hacia
abajo, cada uno con su espesor y sus propiedades, más la profundidad del nivel
freático. Es la entrada común de casi todos los módulos.

#### Esfuerzos in situ

$$\sigma_v(z) = \sum \gamma_i \, h_i \qquad u(z) = \gamma_w \,(z - z_w) \ge 0 \qquad \sigma'_v = \sigma_v - u$$

- Sobre el nivel freático se usa **gamma**; debajo, **gamma_sat** (si se deja
  vacío se usa gamma).
- $z_w$ es la profundidad del nivel freático y $\gamma_w = 9.81$ kN/m³.

#### Qué propiedad usa cada cálculo

| Propiedad | Uso |
|---|---|
| c, phi | Capacidad portante, empujes, taludes |
| E | Asentamiento inmediato (Schmertmann) |
| Cc, e0 | Consolidación de arcillas normalmente consolidadas |
| Cr, OCR | Consolidación de arcillas sobreconsolidadas |

Las celdas vacías toman un valor neutro: c = 0, phi = 0, OCR = 1; sin E no se
calcula el asentamiento inmediato del estrato y sin Cc no se calcula su
consolidación.

#### Recomendaciones

- El perfil debe ser lo bastante profundo para la zona de influencia del
  cálculo: al menos Df + B bajo una zapata (falla por capacidad portante), unas
  2B a 4B para asentamientos y por debajo del pie del talud para taludes.
- Use parámetros efectivos ($c'$, $\phi'$) para análisis drenados y $s_u$ con $\phi = 0$
  para análisis no drenados de arcillas a corto plazo.
