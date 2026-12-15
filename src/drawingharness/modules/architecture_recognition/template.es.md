# Introducción

Este documento presenta los muros y las aberturas reconocidos en el plano de arquitectura que entrega el proyecto, para usarlos como base de los planos de las demás disciplinas.

# Datos de diseño

Fuente: @@SOURCE@@, con @@STROKES@@ trazos. Se buscan muros de @@THICKNESS_RANGE@@ m de espesor y aberturas de @@OPENING_RANGE@@ m de ancho.

# Metodología general de cálculo

Un trazo tan grueso como un muro es un muro dibujado como banda; dos trazos paralelos separados lo que mide el espesor de un muro, y que se superponen a lo largo de un buen tramo, son sus dos caras. El espesor en el que coincide la mayoría de los candidatos, pesando cada uno por su longitud y su espesor, es el espesor de los muros del plano. Los candidatos de ese espesor se unen a lo largo de su línea en muros, y los grupos de muros mucho menores que el edificio (cotas, marcos, textos) se descartan.

Un hueco entre dos tramos de una misma línea de muro, del ancho de una abertura, es una puerta si en él gira un arco del plano, una ventana si corren trazos a lo largo de él, y un vano en otro caso.

# Desarrollo del cálculo

## Muros

@@TABLE_WALLS@@

## Aberturas

@@TABLE_OPENINGS@@

## Locales

@@ROOMS@@

# Resultados

Se reconocieron @@WALL_COUNT@@ tramos de muro de @@THICKNESS@@ m de espesor y @@OPENING_COUNT@@ aberturas. El plano @@DRAWING@@ los reúne en escala real y en milímetros.

![](./assets/architecture_recognition.png){ width=95% }

::: {custom-style="Anexo"}
Figura 1. Muros y aberturas reconocidos sobre los trazos de la fuente.
:::

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Plano de arquitectura entregado por el proyecto.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son la fuente del plano, sus unidades y los rangos y tolerancias del reconocimiento.
