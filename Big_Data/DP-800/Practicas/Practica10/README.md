# Práctica 10

## CTAS

### Ejercicio 1
![CTAS Ejercicio 1](img/CTAs1.png)

### Ejercicio 2
![CTAS Ejercicio 2](img/CTAs2.png)

### Ejercicio 3
1. Sí, es posible insertar dos veces la misma fila con `usuario_id = 1` porque la sentencia `SELECT INTO` no copia restricciones como claves primarias (`PRIMARY KEY`) ni índices de unicidad sobre la nueva tabla.[cite: 36]
2. No es posible insertar una fila con `email` a `NULL` porque la propiedad de anulabilidad (`NOT NULL`) sí se hereda de la tabla original.[cite: 36]

![CTAS Ejercicio 3](img/CTAs3.png)

### Ejercicio 4
![CTAS Ejercicio 4](img/CTAs4.png)

### Ejercicio 5
1. **Nombres de columnas duplicados:** La consulta selecciona `u.pais` y `a.pais` sin usar alias, lo que genera dos columnas con el mismo nombre `pais`.[cite: 38]
2. **Falta de alias en agregación:** La función `COUNT(*)` carece de un nombre de columna expresado mediante un alias.[cite: 38]

![CTAS Ejercicio 5](img/CTAs5.png)

### Ejercicio 6
![CTAS Ejercicio 6](img/CTAs6.png)

### Ejercicio 7
![CTAS Ejercicio 7](img/CTAs7.png)

### Ejercicio 8
![CTAS Ejercicio 8](img/CTAs8.png)

### Ejercicio 9
![CTAS Ejercicio 9](img/CTAs9.png)

### Ejercicio 10
![CTAS Ejercicio 10 Ejecución](img/CTAs10E.png)
![CTAS Ejercicio 10 Resultado](img/CTAs10R.png)

### Ejercicio 11
![CTAS Ejercicio 11](img/CTAs11.png)

### Ejercicio 12
![CTAS Ejercicio 12](img/CTAs12.png)

### Ejercicio 13
![CTAS Ejercicio 13 Ejecución](img/CTAs13E.png)
![CTAS Ejercicio 13 Resultado](img/CTAs13R.png)

---

## Temp Tables

### Ejercicio 1
![Temp Tables Ejercicio 1](img/TempTables1.png)

### Ejercicio 2
Al ejecutar de nuevo solo la sentencia `INSERT`, aparece un error de violación de clave primaria (`PRIMARY KEY constraint violation`), debido a que la tabla `#usuarios_pago` fue definida con `usuario_id` como clave primaria y no permite duplicados.[cite: 48]

![Temp Tables Ejercicio 2](img/TempTables2.png)

### Ejercicio 3
1. Aparece el error de que el objeto `#largas` ya existe en la base de datos, porque `SELECT INTO` intenta crear la tabla y falla si esta ya existe dentro de la misma sesión en `tempdb`.[cite: 49]
2. Si se ejecuta el script original sin corregir en una ventana nueva, la primera vez no falla porque la tabla temporal local no existe en esa sesión.[cite: 49]

![Temp Tables Ejercicio 3](img/TempTables3.png)

### Ejercicio 4
1. El primer lote devuelve $a=2$ y $b=2$.[cite: 50]
2. El segundo lote devuelve un error indicando que la variable de tabla `@paises` debe ser declarada, ya que su alcance finaliza con la instrucción `GO`.[cite: 50]
3. El tercer lote devuelve $e=2$, porque las tablas temporales con `#` persisten durante toda la sesión.[cite: 50]

![Temp Tables Ejercicio 4](img/TempTables4.png)

### Ejercicio 5
![Temp Tables Ejercicio 5 Ejecución](img/TempTables5E.png)
![Temp Tables Ejercicio 5 Resultado](img/TempTables5R.png)

### Ejercicio 6
![Temp Tables Ejercicio 6](img/TempTables6.png)

### Ejercicio 7
![Temp Tables Ejercicio 7](img/TempTables7.png)

### Ejercicio 8
1. Al cerrar la ventana 1, la tabla temporal global `##artistas_semana` se borra automáticamente de la base de datos, haciendo que la consulta en la ventana 2 falle por objeto inexistente.[cite: 53]
2. No es buena idea incluir el email porque las tablas temporales globales son visibles para cualquier usuario de la base de datos, lo que expondría datos personales (PII) afectando a la seguridad y privacidad.[cite: 53]

![Temp Tables Ejercicio 8](img/TempTables8.png)

### Ejercicio 9
1. La consulta sobre `#precios` devuelve `Familiar = 17.99` y `Premium = 10.99`, ya que el `ROLLBACK` revirtió los cambios efectuados sobre la tabla temporal.[cite: 54]
2. La consulta sobre `@cambios` devuelve `Premium = 11.99`, debido a que las variables de tabla no se ven afectadas por el control de transacciones (`ROLLBACK`).[cite: 54]

![Temp Tables Ejercicio 9](img/TempTables9.png)

### Ejercicio 10
![Temp Tables Ejercicio 10 Ejecución](img/TempTables10E.png)
![Temp Tables Ejercicio 10 Resultado](img/TempTables10R.png)

### Ejercicio 11
![Temp Tables Ejercicio 11](img/TempTables11.png)

### Ejercicio 12
![Temp Tables Ejercicio 12 Ejecución](img/TempTables12E.png)
![Temp Tables Ejercicio 12 Resultado](img/TempTables12R.png)

---

## Stored Procedures

### Ejercicio 1
![Stored Procedures Ejercicio 1](img/StoredProcedures1.png)

### Ejercicio 2
Devuelve un conjunto de resultados vacío con los nombres de las tres columnas pero sin filas. Desde fuera no se distingue si el artista no existe o si existe pero no tiene canciones asociadas.[cite: 59]

![Stored Procedures Ejercicio 2](img/StoredProcedures2.png)

### Ejercicio 3
1. Error Msg 201 por falta del parámetro obligatorio `@hasta`.[cite: 60]
2. Devuelve 2 filas.[cite: 60]
3. Error Msg 8114 por fallo de conversión de tipo de datos al pasar la cadena `'Free'` en la posición del parámetro entero `@top`.[cite: 60]
4. Error Msg 119 porque no se pueden combinar parámetros nombrados con posicionales a continuación.[cite: 60]
5. Devuelve 0 filas sin dar error, ya que la condición de rango de fechas no se cumple.[cite: 60]

### Ejercicio 4
![Stored Procedures Ejercicio 4](img/StoredProcedures4.png)

### Ejercicio 5
No se puede distinguir si un usuario no existe o si existe pero no tiene reproducciones, ya que en ambos casos la consulta evalúa agregaciones sobre conjuntos nulos y retorna 0 reproducciones y 0.0 minutos.[cite: 61]

![Stored Procedures Ejercicio 5](img/StoredProcedures5.png)

### Ejercicio 6
![Stored Procedures Ejercicio 6 Ejecución](img/StoredProcedures6E.png)
![Stored Procedures Ejercicio 6 Resultado](img/StoredProcedures6R.png)

### Ejercicio 7
![Stored Procedures Ejercicio 7](img/StoredProcedures7.png)

### Ejercicio 8
El `SELECT` final devuelve cuatro filas. Si se añade `THROW;` antes de `END CATCH;`, el error es relanzado a la sesión, interrumpiendo la ejecución del script y evitando que se ejecuten tanto la inserción del paso 7 como el `SELECT` final.[cite: 64]

![Stored Procedures Ejercicio 8](img/StoredProcedures8.png)

### Ejercicio 9
![Stored Procedures Ejercicio 9 Ejecución](img/StoredProcedures9E.png)
![Stored Procedures Ejercicio 9 Resultado](img/StoredProcedures9R.png)

---

## Triggers

### Ejercicio 1
No cambia nada en `altas_artistas`. La tabla `altas_artistas` guarda una auditoría de eventos de inserción (`AFTER INSERT`) y no se ve alterada por operaciones de borrado sobre la tabla `artistas`.[cite: 66]

![Triggers Ejercicio 1](img/Triggers1.png)

### Ejercicio 2
El aviso aparece tres veces (en las instrucciones a, b y e). La instrucción d da el error Msg 547 por violación de clave foránea antes de ejecutar el trigger.[cite: 67]

![Triggers Ejercicio 2](img/Triggers2.png)

### Ejercicio 3
1. `inserted = 4`, `deleted = 4`.[cite: 68]
2. `inserted = 0`, `deleted = 0`.[cite: 68]
3. `inserted = 2`, `deleted = 0`.[cite: 68]
4. `inserted = 1`, `deleted = 1`.[cite: 68]
5. `inserted = 10`, `deleted = 10`.[cite: 68]

![Triggers Ejercicio 3 Ejecución](img/Triggers3E.png)
![Triggers Ejercicio 3 Resultado](img/Triggers3R.png)

### Ejercicio 4
![Triggers Ejercicio 4](img/Triggers4.png)

### Ejercicio 5
En el apartado b) el trigger falla con un error de subconsulta que devuelve más de un valor, impidiendo la inserción; la tabla reproducciones se queda con 44 filas. En el apartado d) el contador marca 10 para la canción 103 aunque en realidad hay 7 reproducciones, lo que demuestra que los contadores mantenidos mediante triggers `AFTER INSERT` son frágiles si no se manejan también los eventos `DELETE` y `UPDATE`.[cite: 70]

![Triggers Ejercicio 5 Ejecución](img/Triggers5E.png)
![Triggers Ejercicio 5 Resultado](img/Triggers5R.png)

### Ejercicio 6
![Triggers Ejercicio 6](img/Triggers6.png)

### Ejercicio 7
![Triggers Ejercicio 7](img/Triggers7.png)

### Ejercicio 8
1. Restricción CHECK.[cite: 73]
2. Restricción UNIQUE.[cite: 73]
3. Restricción FOREIGN KEY.[cite: 73]
4. Trigger (requiere consultar otra tabla).[cite: 73]
5. Restricción CHECK.[cite: 73]
6. Trigger (requiere guardar un registro de auditoría en otra tabla).[cite: 73]
7. Trigger (requiere comparar valores previos y nuevos).[cite: 73]
8. Restricción NOT NULL.[cite: 73]

### Ejercicio 9
1. 0 transacciones abiertas y 9 artistas.[cite: 73]
2. 10 artistas.[cite: 73]
3. 50130 `dbo.trg_reproducciones_fecha_alta`: Hay reproducciones anteriores a la fecha de alta de su usuario.[cite: 73]

![Triggers Ejercicio 9](img/Triggers9.png)

### Ejercicio 10
En el apartado a) salta un error Msg 547 de restricción CHECK debido a los valores de plan no reconocidos y la tabla queda con 0 filas.[cite: 74]

![Triggers Ejercicio 10 Ejecución 1](img/Triggers10E1.png)
![Triggers Ejercicio 10 Ejecución 2](img/Triggers10E2.png)
![Triggers Ejercicio 10 Resultado](img/Triggers10R.png)

### Ejercicio 11
b) Si se borrara la tabla `log_vistas` sin borrar el trigger DDL, cualquier intento de crear, modificar o borrar una vista fallaría debido a que el trigger no podría insertar en la tabla de log y revertiría la operación DDL.[cite: 76]

![Triggers Ejercicio 11 Ejecución](img/Triggers11E.png)
![Triggers Ejercicio 11 Resultado](img/Triggers11R.png)

### Ejercicio 12
d) No protesta al activarse, ya que la instrucción `ENABLE TRIGGER` no valida los datos existentes en la tabla.[cite: 77]
f) Una restricción CHECK o FOREIGN KEY puede validarse retroactivamente usando `WITH CHECK` garantizando integridad de datos, mientras que un trigger solo evalúa operaciones futuras. Después de un mantenimiento así debe quedar asentado un registro de auditoría en los logs del sistema.[cite: 77]

![Triggers Ejercicio 12](img/Triggers12.png)
