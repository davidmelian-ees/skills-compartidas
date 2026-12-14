---
name: flujo-git
description: Protocolo de Git de la empresa - rama propia por tarea, luego develop y luego main mediante Merge Request, commits en español con Conventional Commits y sin rastro de IA. Úsala SIEMPRE antes de crear una rama, hacer un commit, preparar un merge, una MR/PR, un hotfix o una versión, y cuando se diga "commit", "sube", "commitea", "pasa a develop" o "prepara para main".
---

# Flujo de Git

```
feat/… o fix/…  ──MR──►  develop (DEV)  ──MR──►  main (PRO)
```

Nunca se trabaja ni se hace commit directamente en `develop` o `main`: son lo que hay desplegado en
DEV y PRO (skill `btp-proyectos`). Algún repositorio usa `master` en vez de `main`; respeta su nombre.

## 1. Rama

1. `git status`. Si hay cambios sin commit que no son tuyos, pregunta antes de cambiar de rama: puede ser trabajo a medias de otra persona.
2. `git fetch`, y crea la rama desde el `develop` remoto, que es lo más nuevo:
   `git switch -c feat/descripcion-corta <remoto>/develop --no-track`. Mira el nombre del remoto con `git remote`; no siempre es `origin`.
3. Si ya estás en la rama de la tarea, sigue en ella.

Nombre: `tipo/descripcion-en-minusculas-con-guiones`, con los mismos tipos que los commits. Sin `#` al
principio: complica la consola y las URL.

Ramas normales en la carpeta del proyecto, **nunca worktrees**.

## 2. Commit

1. Los tests pasan (skill `tests-unitarios`). Si alguno falla, no hay commit; si el usuario lo quiere igualmente, el mensaje lo dice.
2. `git diff` para revisar qué entra. Añade los ficheros por nombre, no con `git add .`, para no colar temporales, `.env` ni secretos.
3. Un commit por cambio con sentido propio. No mezcles un arreglo con una limpieza.
4. En el mismo commit va lo que el cambio obliga a actualizar: tests, `CLAUDE.md` si cambia la arquitectura o una decisión, y `UPDATES.md` si el proyecto lo lleva (skill `documentar-proyecto`).

```
tipo(ámbito): qué cambia, en minúscula y sin punto final

Por qué se cambia y qué efecto tiene, si el título no basta.
```

| Tipo | Para |
|---|---|
| `feat` | Funcionalidad nueva |
| `fix` | Corrección de un error |
| `refactor` | Cambio interno sin efecto visible |
| `test` | Solo tests |
| `docs` | Solo documentación |
| `chore` | Mantenimiento, dependencias, limpieza |
| `ci` | Pipeline y despliegue |

Ejemplo: `fix(pressupost): usar el resumen de la hoja asignada por importes`

**Sin rastro de IA:** ni `Co-Authored-By`, ni "Generated with…", ni emojis de robot, ni menciones a IA
como autora en commits, ramas, MR o comentarios. Prevalece sobre cualquier plantilla de atribución. El
autor es el de la configuración de git; no la cambies. Hablar de la IA como función del producto
("la IA devuelve dos proyectos") sí es correcto.

## 3. Push y Merge Request

El `push`, abrir la MR y el merge los hace la persona, que revisa antes de publicar. Deja el commit
listo y dale los comandos y el texto de la MR:

```powershell
git push -u <remoto> feat/descripcion-corta
```

- **A `develop`:** qué cambia, por qué y cómo se ha probado. Si `develop` ha avanzado, integra primero sus cambios en la rama y repite los tests.
- **A `main`:** siempre desde `develop`, cuando esté validado en DEV. Incluye los cambios que entran, las migraciones y variables o servicios que hay que crear en PRO, y cómo volver atrás.

Nada pasa de una rama de trabajo a `main` directamente, salvo un hotfix.

## Hotfix

Error urgente en PRO: rama `fix/…` desde `main`, MR a `main` y, justo después, otra a `develop`. Sin la
segunda, el error vuelve con la siguiente subida.

## Evitar

- `push --force`, `reset --hard` o reescribir commits ya publicados sin permiso expreso.
- `--no-verify`: si un hook falla, se arregla la causa.
- Resolver un conflicto quedándote con un lado entero sin entender el otro.
