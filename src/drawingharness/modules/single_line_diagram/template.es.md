# Introducción

Esta memoria emite los diagramas unifilares de los tableros de la instalación. Los dibujos se producen con los circuitos, los dispositivos de protección y las secciones de cable que publica la disciplina de baja tensión; esta memoria los dibuja y no calcula ingeniería. El rótulo, la lámina y los símbolos provienen de las bases de dibujo y de la biblioteca de símbolos.

# Datos de diseño

## Disposición

| Parámetro | Valor |
|---|---|
| Formato de lámina | @@SHEET_FORMAT@@ |
| Distancia entre columnas de circuito | @@PITCH@@ mm |
| Margen al borde del área de dibujo | @@MARGIN@@ mm |
| Columnas de circuito por lámina | @@COLUMNS@@ |
| Prefijo del código de plano | @@CODE_PREFIX@@ |

## Tableros y circuitos

| Tableros | Circuitos | Láminas |
|---|---|---|
| @@BOARD_COUNT@@ | @@CIRCUIT_COUNT@@ | @@SHEET_COUNT@@ |

# Metodología general de cálculo

Cada tablero es una barra horizontal de la que cuelga una columna por circuito: dispositivo de protección, cable y carga, unidos puerto a puerto. Las columnas se separan a una distancia fija y el tablero continúa en otra lámina cuando las columnas no caben a lo ancho del área de dibujo. Cada símbolo se toma por identificador de la biblioteca, las capas del catálogo de estilos y la lámina de los datos IRAM.

# Desarrollo del cálculo

Las únicas verificaciones son geométricas: cada circuito tiene un símbolo asignado para su protección, su cable y su carga, y su columna cabe en la altura del área de dibujo.

# Resultados

@@SHEETS_TABLE@@

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Circuitos, dispositivos de protección y secciones de cable: disciplina de baja tensión, a través del contrato de comunicación.
- Datos de lámina IRAM 4504 y 4508 (valores pendientes de revisión); símbolos IEC 60617.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son los de la sección de datos de diseño.
