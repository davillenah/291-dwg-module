# Introducción

Este documento define el recorrido de cada circuito sobre las bandejas y los caños dibujados, su longitud y la medida de cada canalización según los cables que lleva.

# Datos de diseño

La red tiene @@NODES@@ nodos y @@STRETCHES@@ tramos, declarados por el proyecto. Los circuitos y la sección de sus cables son los del diseño de baja tensión. Límites de ocupación: @@TRAY_FILL@@ % en bandeja y @@CONDUIT_FILL@@ % en caño para uno, dos o más cables; una ocupación por encima del @@NEAR@@ % del límite se informa como cercana.

# Metodología general de cálculo

Cada circuito toma el camino más corto desde su origen hasta su destino pasando por los nodos que el proyecto indica. Un caño lleva un solo circuito y queda bloqueado para los demás; una bandeja lleva todos los que pasan. Un pleno suma su altura una vez a cada circuito que lo atraviesa. La longitud de cada tramo es la distancia entre sus nodos.

Cada canalización adopta la menor medida comercial cuya sección libre contiene la de sus cables dentro del límite de ocupación. El diámetro exterior de cada cable es el de la sección inmediata superior de la tabla del proyecto.

# Desarrollo del cálculo

## Recorridos

@@TABLE_ROUTES@@

## Canalizaciones

@@TABLE_RACEWAYS@@

# Resultados

@@ROUTED@@ circuitos tienen recorrido. El plano @@DRAWING@@ reúne la red con la medida de cada tramo, en escala real y en milímetros.

![](./assets/cable_routing.png){ width=95% }

Piezas de bandeja contadas sobre el plano (tramos rectos en secciones enteras):

@@TRAY_BILL@@

::: {custom-style="Anexo"}
Figura 1. Recorridos y ocupación de las canalizaciones.
:::

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Circuitos y secciones entregados por el diseño de baja tensión mediante el contrato de comunicación.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son los nodos, los tramos, los recorridos pedidos, la tabla de diámetros de cable y las medidas comerciales de bandejas y caños.
