# Introducción

Esta memoria fija las bases de dibujo del proyecto: la lámina, la escala, las unidades, las disciplinas incluidas y los datos del rótulo que debe seguir todo plano. No calcula ingeniería: valida lo que declara el proyecto y el área de la lámina que queda libre para el dibujo. Los valores de la lámina provienen de los datos IRAM del harness y siguen pendientes de revisión hasta que una persona los apruebe.

# Datos de diseño

## Proyecto

| Ítem | Valor |
|---|---|
| Cliente | @@CLIENT@@ |
| Sitio | @@SITE@@ |
| Localidad | @@LOCALITY@@ |

## Lámina y escala

| Parámetro | Valor |
|---|---|
| Formato de lámina | @@SHEET_FORMAT@@ |
| Lista de modificaciones sobre el rótulo | @@MODIFICATIONS_LIST@@ |
| Escala | @@SCALE@@ |
| Unidades de dibujo | @@UNITS@@ |
| Disciplinas incluidas | @@DISCIPLINES@@ |

## Rótulo

| Campo | Valor |
|---|---|
| Empresa | @@COMPANY@@ |
| Dibujado por | @@DRAWN_BY@@ |
| Revisado por | @@CHECKED_BY@@ |
| Aprobado por | @@APPROVED_BY@@ |
| Revisión | @@REVISION@@ |
| Estado | @@STATUS@@ |
| Fecha de emisión | @@ISSUE_DATE@@ |

# Metodología general de cálculo

El único cálculo es geométrico. La zona útil de la lámina es el área dentro de la franja de coordenadas; el área de dibujo es esa zona menos una banda a todo su ancho, tan alta como el rótulo y, cuando se usa, la lista de modificaciones. El tamaño real cubierto es el tamaño en papel por el denominador de la escala.

# Desarrollo del cálculo

La geometría de la lámina se lee de los datos de norma (IRAM 4504 y 4508). Nada está fijo en el código.

# Resultados

| Resultado | Valor |
|---|---|
| Área libre de dibujo en papel | @@FREE_WIDTH@@ mm × @@FREE_HEIGHT@@ mm |
| Tamaño real cubierto a la escala | @@REAL_WIDTH@@ m × @@REAL_HEIGHT@@ m |

# Conclusiones

Todo plano del proyecto toma de aquí la lámina, la escala, las unidades y los datos del rótulo. Un cambio en estos datos obliga a dibujar de nuevo toda lámina que los lea.

# Referencias

- IRAM 4504 e IRAM 4508 (valores pendientes de revisión).
- Datos aportados por el proyecto.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son los de la sección de datos de diseño.
