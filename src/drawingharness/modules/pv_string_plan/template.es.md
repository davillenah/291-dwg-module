# Introducción

Este documento presenta el plano de conexionado de strings del generador fotovoltaico: la ubicación de cada módulo, el string al que pertenece, el orden en que se conecta y el punto donde llega al inversor.

# Datos de diseño

La ubicación de los módulos, los strings y la posición del inversor son los del diseño fotovoltaico, recibidos mediante el contrato de comunicación. El generador tiene @@MODULES@@ módulos en @@STRINGS@@ strings, conectados a @@INVERTERS@@ inversor(es).

# Metodología general de cálculo

Cada módulo se dibuja con su contorno real, centrado en su posición y orientado según el rumbo de las filas. Cada string se dibuja como el recorrido que une los centros de sus módulos en el orden de conexión, desde su extremo positivo (+) hasta su extremo negativo (-).

# Desarrollo del cálculo

@@TABLE_STRINGS@@

# Resultados

El plano @@DRAWING@@ reúne los módulos y los strings, en escala real y en milímetros.

![](./assets/pv_string_plan.png){ width=95% }

::: {custom-style="Anexo"}
Figura 1. Conexionado de strings.
:::

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Ubicación de los módulos y strings entregados por el diseño fotovoltaico mediante el contrato de comunicación.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada propios del plano son su código, la altura de los textos y el tamaño de la marca del inversor.
