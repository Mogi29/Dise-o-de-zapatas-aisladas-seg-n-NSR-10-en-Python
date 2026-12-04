#### Correcciones del número de golpes (Skempton, 1986)

$$N_{60} = N\,\frac{E_r}{60}\,\eta_B\,\eta_S\,\eta_R$$

| Factor | Valores |
|---|---|
| $E_r$ | eficiencia del martillo en %; 60 es la referencia |
| $\eta_B$ (diámetro de perforación) | 60 a 120 mm: 1.00; 150 mm: 1.05; 200 mm: 1.15 |
| $\eta_S$ (muestreador) | estándar: 1.00; sin camisa: 1.10 a 1.20 |
| $\eta_R$ (longitud de barras) | menos de 4 m: 0.75; 4 a 6 m: 0.85; 6 a 10 m: 0.95; 10 m o más: 1.00 |

#### Corrección por confinamiento (Liao y Whitman, 1986)

$$(N_1)_{60} = C_N\,N_{60} \qquad C_N = \sqrt{p_a / \sigma'_v} \le 1.7$$

con $p_a$ = 100 kPa.

#### Correlaciones

- **Ángulo de fricción de arenas** (Hatanaka y Uchida, 1996):
  $\phi = \sqrt{20\,(N_1)_{60}} + 20$.
- **Densidad relativa** de arenas normalmente consolidadas (Skempton, 1986):
  $D_r = \sqrt{(N_1)_{60} / 60}$.
- **Resistencia no drenada** de arcillas (Stroud, 1974): $s_u = K\,N_{60}$, con
  K cercano a 4.4 kPa (entre 3.5 y 6.5).
- **Módulo de elasticidad** de arenas (Kulhawy y Mayne, 1990):
  $E_s = \alpha\,p_a\,N_{60}$, con $\alpha$ = 5 (arenas con finos), 10 (arenas
  limpias normalmente consolidadas) o 15 (sobreconsolidadas).

Las correlaciones son aproximadas: sirven para prediseño y para contrastar
con ensayos de laboratorio, no para reemplazarlos.

### Perfil de diseño

El cuadro **Perfil de diseño** resume el sondeo en un valor por estrato del
perfil, como se hace al interpretar un sondeo a mano. Se toman las lecturas de
cada estrato: si la mayoría tiene comportamiento granular, se promedian phi (y
E', si el ensayo lo da) con c = 0; si la mayoría es fina, c = su promedio con
phi = 0 (análisis no drenado). Un estrato sin lecturas conserva sus datos. Es
un punto de partida: el promedio no siempre es el valor de diseño adecuado.
