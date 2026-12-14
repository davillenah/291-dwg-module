# Introducción

Esta memoria emite los diagramas multifilares de los tableros de la instalación. Los dibujos se producen con los circuitos, los dispositivos de protección y las secciones de cable que publica la disciplina de baja tensión; esta memoria los dibuja y no calcula ingeniería. El rótulo, la lámina y los símbolos provienen de las bases de dibujo y de la biblioteca de símbolos.

# Datos de diseño

## Disposición

| Parámetro | Valor |
|---|---|
| Formato de lámina | @@SHEET_FORMAT@@ |
| Distancia entre columnas de circuito | @@PITCH@@ mm |
| Distancia entre conductores | @@CONDUCTOR_PITCH@@ mm |
| Polos de un circuito monofásico | @@POLES_SINGLE@@ |
| Polos de un circuito trifásico | @@POLES_THREE@@ |
| Prefijo del código de plano | @@CODE_PREFIX@@ |

## Tableros y circuitos

| Tableros | Circuitos | Láminas |
|---|---|---|
| @@BOARD_COUNT@@ | @@CIRCUIT_COUNT@@ | @@SHEET_COUNT@@ |

# Metodología general de cálculo

Cada tablero es un conjunto de líneas de barra horizontales, una por conductor, de las que cuelga una columna por circuito: cada conductor del circuito baja hasta los polos de su dispositivo de protección y sigue hasta la carga. Las columnas se separan a una distancia fija y el tablero continúa en otra lámina cuando las columnas no caben a lo ancho del área de dibujo. Cada símbolo se toma por identificador de la biblioteca, las capas del catálogo de estilos y la lámina de los datos IRAM.

# Desarrollo del cálculo

Las únicas verificaciones son geométricas: cada dispositivo de protección tiene un símbolo multifilar para su cantidad de polos, los puertos del símbolo están separados como las líneas de barra y cada columna cabe en la altura del área de dibujo.

# Resultados

@@SHEETS_TABLE@@

# Conclusiones

Los conductores de cada circuito se dibujan desde la barra hasta su carga o su rótulo. Un cambio en los circuitos o en los dispositivos de protección de la disciplina de baja tensión exige dibujar de nuevo toda lámina que los lea.

# Referencias

- Circuitos, dispositivos de protección y secciones de cable: disciplina de baja tensión, a través del contrato de comunicación.
- Datos de lámina IRAM 4504 y 4508 (valores pendientes de revisión); símbolos IEC 60617.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son los de la sección de datos de diseño.
