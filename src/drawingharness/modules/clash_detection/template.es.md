# Introducción

Este documento verifica que los elementos de las distintas disciplinas no se interfieran: que no ocupen el mismo espacio, que respeten las separaciones pedidas entre disciplinas y que ninguno quede dentro del espacio de mantenimiento de un equipo.

# Datos de diseño

Se verifican @@ELEMENTS@@ elementos de las disciplinas @@DISCIPLINES@@, con su recorrido en planta, su ancho, su franja de alturas y el espacio libre que pide cada equipo. Las separaciones entre disciplinas las declara el proyecto:

@@TABLE_RULES@@

# Metodología general de cálculo

Cada elemento es un recorrido en planta con un ancho y una franja de alturas. Entre dos elementos de disciplinas distintas se mide la separación en planta, descontados sus medios anchos, y la separación en altura; la separación en el espacio combina las dos. Hay choque cuando la separación en el espacio es nula o negativa; falta espacio de mantenimiento cuando, a las mismas alturas, la separación en planta es menor que el espacio libre que pide uno de ellos; y la separación es insuficiente cuando es menor que la pedida entre sus disciplinas. Para cada par vale la regla que lo nombra más específicamente. Los elementos de una misma disciplina no se comparan: su coordinación es tarea de esa disciplina.

# Desarrollo del cálculo

@@TABLE_CLASHES@@

# Resultados

Se encontraron @@HARD@@ choques, @@MAINTENANCE@@ espacios de mantenimiento invadidos y @@CLEARANCE@@ separaciones insuficientes.

# Conclusiones

@@OPEN_MATTERS@@

# Referencias

- Elementos y separaciones declarados por el proyecto.

# Anexos

## Anexo A - Datos de entrada

Los datos de entrada son los elementos de cada disciplina y las separaciones pedidas entre disciplinas.
