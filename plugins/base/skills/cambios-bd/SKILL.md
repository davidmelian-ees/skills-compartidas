---
name: cambios-bd
description: Cómo cambiar una base de datos PostgreSQL sin romper nada - migraciones SQL numeradas e idempotentes, compatibles con la versión desplegada, y DATABASE_STRUCTURE.md al día. Úsala SIEMPRE que se cree o modifique una tabla, columna, índice, vista o permiso, cuando el código empiece a leer o escribir una columna nueva, y cuando se diga "migración", "ALTER TABLE" o "modelo de datos".
---

# Cambios en la base de datos

## Antes

1. Lee `DATABASE_STRUCTURE.md` y las migraciones existentes: numeración, esquema y prefijos.
2. Mira de quién es la tabla. Si la comparten varias aplicaciones, no cambies las de otra sin permiso de su responsable: crea la tuya en tu esquema o con tu prefijo.

## La migración

Un fichero por cambio en `db/migrations/NNN_descripcion.sql`, con el número siguiente al último. Una
migración ya aplicada no se edita: se corrige con otra nueva.

```sql
-- 014_facturas_estado.sql
-- Motivo: distinguir facturas pendientes de pagadas en el listado.
BEGIN;

ALTER TABLE mi_app.facturas
  ADD COLUMN IF NOT EXISTS estado VARCHAR(20) NOT NULL DEFAULT 'pendiente';

CREATE INDEX IF NOT EXISTS idx_facturas_estado ON mi_app.facturas (estado);

COMMIT;
```

- **Idempotente:** `IF NOT EXISTS`, `ON CONFLICT DO NOTHING`, `CREATE OR REPLACE VIEW`. Lo que no lo admite, como una clave foránea, va en un bloque `DO $$` que comprueba antes si existe. Ejecutarla dos veces debe dejar lo mismo.
- **Esquema explícito** en cada objeto, sin depender del `search_path`.
- **Fechas** en `TIMESTAMPTZ`.
- **Tablas grandes:** `CREATE INDEX CONCURRENTLY` para no bloquear escrituras. No puede ir dentro de `BEGIN`/`COMMIT`, así que va en su propio fichero.
- **Datos de prueba** en `db/seed/`, nunca en una migración.

## Compatible con lo que está desplegado

La migración se aplica antes que el código nuevo, así que durante un rato el código antiguo trabaja con
la estructura nueva:

- Añadir una columna opcional o con valor por defecto es seguro.
- Renombrar, borrar o cambiar un tipo se hace en dos entregas: primero se añade lo nuevo y se copian los datos; cuando ya nadie usa lo antiguo, se borra.

`DROP`, `TRUNCATE`, y `UPDATE` o `DELETE` masivos necesitan permiso expreso, una copia de los datos y un
`SELECT count(*)` previo de las filas afectadas.

## Aplicarla

1. En DEV, dos veces seguidas: la segunda demuestra que es idempotente.
2. Pasa los tests y comprueba la aplicación.
3. En PRO la aplica o la autoriza una persona, antes de desplegar el código que la necesita. Deja escrito en la Merge Request el orden y cómo volver atrás.

## DATABASE_STRUCTURE.md

En el mismo commit, refleja:

- Tabla o vista: para qué sirve, columnas, claves, índices y relaciones.
- Quién escribe y quién solo lee, sobre todo en tablas compartidas. Corrige frases como "nunca escribe" si ya no son ciertas.
- El porqué de lo que no es evidente, por ejemplo un campo de control de sincronización.

También cuenta como cambio empezar a usar una columna ajena que antes no se leía, aunque no haya migración.
