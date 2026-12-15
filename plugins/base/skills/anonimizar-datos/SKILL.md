---
name: anonimizar-datos
description: Anonimizar SIEMPRE la información sensible antes de que llegue a una IA - personas, DNI, correos, teléfonos, cuentas, clientes, credenciales. Incluye un script que limpia el fichero en el propio equipo. Úsala ANTES de abrir o leer un fichero que pueda llevar datos reales (logs, exportaciones, CSV, Excel, correos, contratos, tickets, volcados de base de datos), al consultar una base de datos con datos reales, al preparar datos de prueba, y al programar una app que envíe texto a un modelo. No hace falta si el modelo se ejecuta en local.
---

# Anonimizar antes de usar una IA

Lo que la IA lee ya ha salido del equipo. Por eso se anonimiza **antes de leer**: abrir el fichero para
limpiarlo llega tarde.

## Lo que ya se hace solo

El plugin revisa cada sesión de Claude Code o de Copilot CLI en el propio equipo y cambia correos, DNI/NIE, IBAN, tarjetas, teléfonos y números
de la Seguridad Social por marcas:

- **Mensajes:** si llevan datos, no se envían y la persona recibe la versión limpia. En Copilot se envían ya anonimizados. Un `@fichero` con datos se frena en los dos.
- **Lo que devuelven `Read`, `Grep`, `Bash` y `PowerShell`:** llega ya con marcas.
- **Escrituras:** se rechaza la que pisaría un dato real con una marca.

Si ves una marca, trabaja con ella: no busques el valor por otro camino.

**No cubre**, y ahí la responsabilidad es tuya:

- Nombres, direcciones y empresas, salvo los que la persona apunte en `~/.anonimizar/terminos.txt`.
- En Claude Code, comandos que terminan con error: su salida llega entera. Lee los ficheros con datos usando `Read`, no con comandos.
- Conectores MCP (correo, Jira, bases de datos), imágenes, PDF y adjuntos.

## Modelos locales

Si el modelo se ejecuta en el equipo o en infraestructura propia, no hace falta anonimizar: los datos no salen.

- Cuenta **dónde se ejecuta el modelo**, no la dirección: `localhost` puede ser un proxy hacia la nube, y Ollama también ofrece modelos en la nube (etiqueta `cloud`). Ante la duda, trátalo como externo.
- Un fichero con datos se puede pasar **por ruta** a un modelo local (por ejemplo, `local_resumir`). Lo que devuelva sí lo lees tú: pide que la respuesta no lleve datos personales.
- Si toda la sesión usa un modelo local, la persona lo desactiva con la variable `ANONIMIZAR_DATOS=no` antes de abrirla. No la pongas ni la propongas para saltarte un bloqueo.

## Qué es sensible

| Tipo | Ejemplos |
|---|---|
| Personas | Nombre, DNI/NIE, correo, teléfono, dirección, matrícula, número de empleado, IP |
| Especialmente protegido | Salud, afiliación sindical, religión, ideología, orientación sexual, biometría, menores |
| Dinero | IBAN, tarjeta, nómina |
| Empresa | Cliente, contrato, oferta, precio no público, CIF |
| Acceso | Contraseñas, tokens, claves (skill `secretos`) |

Quitar el nombre no siempre basta: cargo, centro y fecha juntos pueden señalar a una sola persona.

## Con un fichero

Para lo que no se hace solo, o para entregar un fichero limpio.

El script `scripts/anonimizar.py` de esta skill funciona sin conexión y solo muestra recuentos. Necesita
Python 3.8 o posterior: `py -3` en Windows, `python3` en macOS y Linux.

1. **No abras el fichero** si puede llevar nombres o datos que el plugin no detecta. Deduce el contenido por su nombre y origen, o pregunta.
2. Mira qué hay: `anonimizar.py revisar datos.csv`
3. Pregunta qué nombres de personas, clientes u obras aparecen. El script **no los reconoce solo**. Hay dos formas de indicárselos:
   - `--columnas nombre,apellidos,direccion`: oculta enteras esas columnas de un CSV con cabecera.
   - `--terminos lista.txt`: para texto libre. La lista la escribe la persona y tú no la lees.
4. Limpia: `anonimizar.py limpiar datos.csv datos.limpio.csv --columnas nombre,direccion`
5. Trabaja solo con el fichero limpio. Si al leerlo ves un dato real, para, avisa sin repetirlo y vuelve al paso 3.

```text
# lista.txt: TIPO: nombre | otras formas de escribirlo
PERSONA: Nombre Apellido | N. Apellido | Nombre
CLIENTE: Nombre de la empresa | Siglas
```

El mismo valor recibe siempre la misma marca (`[PERSONA_1]`, `[EMAIL_2]`), así que se puede seguir contando,
agrupando y cruzando.

PDF, Word y Excel se convierten antes a texto o CSV en el equipo, sin mostrar el resultado. Las capturas e
imágenes no se pueden limpiar así: pide que las recorten o que describan el problema.

**Para volver a los datos reales**, con la respuesta ya guardada en un fichero:
`anonimizar.py restaurar respuesta.md final.md --mapa <mapa>`. No abras ni el mapa ni el resultado. El mapa
contiene los datos reales: no sale del equipo y se borra al terminar.

## Con una base de datos

- Pide la estructura, recuentos y agregados, no filas. Si hacen falta filas, elige columnas sin datos personales; nunca `SELECT *`.
- Si se necesitan datos reales, la persona los exporta a un fichero y se limpia.

## Datos de prueba, ejemplos y documentación

Siempre inventados: `ana@ejemplo.com`, `12345678Z`. No copies producción "solo para probar". Si un error
depende de un dato real, invéntate otro con la misma forma.

## Al programar una app que usa IA

La app tiene que anonimizar por sí misma: el plugin solo protege las sesiones de Claude Code. Lee
[references/apps.md](references/apps.md) antes de escribir o revisar el código que llama al modelo.

## Si ya se ha enviado un dato real

Deja de usarlo, no lo repitas y dilo: qué tipo de dato y en qué conversación. La persona avisa al responsable
de protección de datos. Si era una credencial, se cambia.

## Límites

- Con mapa, los datos siguen siendo personales a efectos del RGPD, porque se pueden recuperar. Es una protección, no una exención.
- Ningún detector lo encuentra todo: revisa una muestra con la persona si el contenido es delicado.
- Si la tarea no se puede hacer sin el dato real, no decidas tú: pregunta al responsable de esos datos.
