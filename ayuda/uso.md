La aplicación está organizada por **módulos**, como una suite de programas de
geotecnia: cada módulo resuelve un problema (zapatas, muros, taludes, empujes,
asentamientos, SPT) y se elige en el menú lateral. Todos usan el mismo motor de
cálculo, la librería de Python `geotecnia_nsr10`, que también se puede usar sin
la interfaz, desde un script o un cuaderno.

#### La ayuda tiene tres niveles

1. **El signo `?` junto a cada dato.** Al pasar el cursor por encima aparece qué
   es el dato, en qué unidades va y, cuando aplica, un valor típico o el numeral
   de la NSR-10 que lo pide.
2. **El botón `?` de cada cuadro.** Abre una ventana con la teoría del cálculo
   que hace ese cuadro: ecuaciones, hipótesis, limitaciones y referencias.
3. **Esta página de ayuda.** Reúne todos los temas en un árbol, con un buscador.
   Cada ventana de ayuda tiene un enlace para abrir aquí el tema completo.

#### Flujo de trabajo

- Llene los cuadros de entrada en orden, de arriba hacia abajo: geometría,
  suelos, agua, cargas y materiales.
- Revise las verificaciones: cada una muestra el valor calculado, el límite de la
  norma y si cumple.
- Al final de cada módulo está la **memoria de cálculo** en texto plano, para
  copiarla a un informe.

#### Alcance

Los resultados dependen de los parámetros del estudio de suelos y de las
hipótesis de cada método, que se explican en la teoría de cada módulo. La
aplicación es una herramienta de apoyo: el diseño debe revisarlo y firmarlo un
ingeniero responsable.
