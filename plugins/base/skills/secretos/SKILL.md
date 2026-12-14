---
name: secretos
description: Cómo manejar contraseñas, claves de API, tokens y credenciales para que no acaben en Git, en los logs ni en la documentación, y qué hacer si ya se han filtrado. Úsala al añadir o leer una credencial, al tocar .env, manifest, mta.yaml, docker-compose, users.json o un pipeline, antes de publicar o compartir un repositorio, y cuando se diga "contraseña", "API key", "token" o "credenciales".
---

# Secretos y credenciales

## Dónde van

| Entorno | Sitio |
|---|---|
| Local | `.env`, incluido en `.gitignore` |
| Cloud Foundry | Servicio vinculado (`VCAP_SERVICES`) o user-provided service |
| CI/CD | Variables protegidas y enmascaradas, o el almacén de credenciales del servicio |

Al repositorio solo va `.env.example`, con todas las variables y valores inventados. Nunca en `env:` del
manifest, en el código, en el README, en tests ni en ficheros de usuarios iniciales.

En el frontend no hay secretos: todo lo que entra en el `build` (por ejemplo, `VITE_*`) lo puede leer
cualquiera desde el navegador.

## En el código

- Si falta una credencial obligatoria, la aplicación falla al arrancar y nombra la variable. Sin valores por defecto del tipo `|| "changeme"`.
- Los logs no muestran secretos, tampoco recortados. Escribe si están configurados o no: `client_secret: configurado`.
- Cuidado con volcar cabeceras, peticiones o `process.env` completos al depurar o al devolver un error.
- Credenciales distintas para DEV y PRO, con los permisos mínimos.

## Al trabajar con una IA

- No pegues secretos en la conversación ni leas en pantalla un fichero que los tenga. Para saber si una variable existe, lista solo los nombres: `grep -o '^[A-Z_]*=' .env`.
- Si hace falta un valor, lo escribe la persona en su `.env` o en el servicio.

## Antes de un commit

Revisa `git diff --staged` buscando `PASSWORD`, `SECRET`, `TOKEN`, `API_KEY`, `BEGIN PRIVATE KEY` y
URL con usuario y contraseña. Comprueba también los ficheros delicados que ya estén versionados:

```bash
git ls-files | grep -iE '(^|/)\.env$|users\.json$|service-?key|\.pem$|\.key$|default-env\.json$'
```

## Si un secreto ya está en Git

Borrarlo en un commit nuevo no basta: sigue en el historial.

1. **Cámbialo primero** en el sistema de origen, y actualiza el servicio o el `.env`. Es lo único que lo inutiliza.
2. Quítalo del código y pásalo a su sitio.
3. Avisa al responsable del proyecto. Reescribir el historial lo decide él, porque afecta a todos los que tienen el repositorio.

Si encuentras uno mientras haces otra cosa, avisa con el fichero y la línea, sin copiar el valor.
