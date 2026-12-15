# Introducción

Este documento presenta el unifilar del generador fotovoltaico: cómo se agrupan los strings en cada entrada MPPT, la maniobra y la protección contra sobretensiones del lado de corriente continua de cada inversor y su salida de corriente alterna.

# Datos de diseño

Los strings, el módulo, el inversor, la sección de los cables de CC y el alimentador de CA son los del diseño fotovoltaico, recibidos mediante el contrato de comunicación. La protección contra sobretensiones de CC es la que declara el proyecto: clase @@SPD_CLASS@@, corriente de impulso @@SPD_KA@@ kA. Las láminas son formato @@SHEET_FORMAT@@ con el rótulo de las bases de dibujo.

# Metodología general de cálculo

Se dibuja una lámina por inversor. Cada string se representa con el símbolo del generador fotovoltaico, rotulado con la cantidad y la potencia de sus módulos. Los strings de una misma entrada MPPT se unen en una barra; de cada barra baja una línea, a través de su seccionador de CC, a la barra de CC del inversor, de la que cuelga el descargador. Bajo el inversor se dibujan el cable y la protección de su salida de CA.

# Desarrollo del cálculo

@@MPPT_TABLE@@

# Resultados

@@SHEETS_TABLE@@

Se emitieron @@SHEET_COUNT@@ láminas, en SVG y DXF.

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Strings, inversor, módulo y alimentadores entregados por el diseño fotovoltaico mediante el contrato de comunicación.
- Símbolos según IEC 60617, de la biblioteca del harness.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada propios del unifilar son el paso entre strings, los márgenes, la altura de los textos, el prefijo del código de las láminas y la protección contra sobretensiones de CC.
