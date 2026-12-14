---
name: anonimizar-datos
description: Anonimizar SIEMPRE la información sensible antes de que llegue a una IA - personas, DNI, correos, teléfonos, cuentas, clientes, credenciales. Incluye un script que limpia el fichero en el propio equipo. Úsala ANTES de abrir o leer un fichero que pueda llevar datos reales (logs, exportaciones, CSV, Excel, correos, contratos, tickets, volcados de base de datos), al consultar una base de datos con datos reales, al preparar datos de prueba, y al programar una app que envíe texto a un modelo.
---

# Anonimizar antes de usar una IA

Lo que la IA lee ya ha salido del equipo. Por eso se anonimiza **antes de leer**: abrir el fichero para
limpiarlo llega tarde.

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

El script `scripts/anonimizar.py` de esta skill funciona sin conexión y solo muestra recuentos. Necesita
Python 3.8 o posterior: `py -3` en Windows, `python3` en macOS y Linux.

1. **No abras el fichero**, ni con `cat`, `head` o `grep`. Deduce el contenido por su nombre y origen, o pregunta.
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

- Anonimiza en el servidor, en el único módulo que llama al modelo, para que ninguna llamada se lo salte. Incluye embeddings, adjuntos, historial y resultados de herramientas.
- Envía solo los campos necesarios: lo que no se manda no hay que limpiarlo.
- El mapa vive en memoria durante la petición. Restaura los valores en la respuesta, justo antes de mostrarla. En streaming, una marca puede llegar partida: espera a tenerla completa.
- Los logs y el registro de consumo guardan el texto anonimizado, o ninguno.
- Si la anonimización falla, la llamada no se hace.
- Tests: que cada tipo de dato no aparezca en lo que se envía, y que la respuesta vuelva con los valores correctos.

El script sirve de punto de partida, pero no reconoce nombres en texto libre. Para eso hace falta un detector
de entidades que se ejecute en infraestructura propia.

## Si ya se ha enviado un dato real

Deja de usarlo, no lo repitas y dilo: qué tipo de dato y en qué conversación. La persona avisa al responsable
de protección de datos. Si era una credencial, se cambia.

## Límites

- Con mapa, los datos siguen siendo personales a efectos del RGPD, porque se pueden recuperar. Es una protección, no una exención.
- Ningún detector lo encuentra todo: revisa una muestra con la persona si el contenido es delicado.
- Si la tarea no se puede hacer sin el dato real, no decidas tú: pregunta al responsable de esos datos.
