---
name: tests-unitarios
description: Crear y ejecutar siempre tests unitarios con cada cambio de código (pytest en Python, Vitest o Jest en Node), aislados de red, base de datos e IA, y listos para el CI/CD. Úsala SIEMPRE que se escriba o modifique código con lógica - función nueva, endpoint, corrección de un error, refactor - aunque el usuario no pida tests, y cuando diga "prueba", "tests", "cobertura" o "que no rompa nada".
---

# Tests unitarios con cada cambio

Un cambio de lógica no está terminado sin sus tests. Son los que deciden en el CI/CD si la app se
publica (skill `btp-proyectos`), así que deben ser rápidos, repetibles y fallar solo por un error real.

## Cuándo

| Cambio | Qué se hace |
|---|---|
| Función, endpoint o regla nueva | Caso normal, límites y entradas inválidas |
| Corrección de un error | Primero un test que reproduzca el error y **falle**; después el arreglo. Conserva el dato real que lo causó, anonimizado si hace falta |
| Refactor | Los tests existentes pasan sin tocarlos. Si no hay, créalos antes de refactorizar |
| Solo documentación, textos o estilos | No hacen falta |

## Cómo

Sigue lo que ya use el proyecto: framework, carpeta, nombres y datos de prueba. Si no hay nada:

| Lenguaje | Framework | Fichero | Comando |
|---|---|---|---|
| Python | pytest | `tests/test_<modulo>.py` | `python -m pytest -q` |
| Node | Vitest | `tests/<modulo>.test.js` | `npm test` |
| CAP ya con Jest | Jest | `tests/<modulo>.test.js` | `npm test` |

En Python usa el intérprete del entorno virtual del proyecto (`.venv/Scripts/python.exe` en Windows).

- **Aislados:** sin red, base de datos, IA, otros servicios ni `.env`. Sustituye esas dependencias por dobles; lo que se prueba es nuestro código.
- **Deterministas:** sin fechas actuales, aleatorios, orden de ejecución ni esperas reales. Fija el reloj y los valores.
- **Un comportamiento por test**, con un nombre que lo describa: `test_factura_sin_iva_no_suma_al_total`.
- **Comprueba resultados concretos** (`== 1210.00`), no solo que no falle o que no sea nulo.
- **Incluye el caso contrario:** si una regla nueva actúa en una situación, prueba también que no actúa en la parecida. Es lo que evita romper lo que ya funcionaba.
- Para código que trata respuestas de la IA, usa respuestas guardadas: la IA no contesta igual dos veces.

Si el código es difícil de probar, separa la lógica de la entrada y salida en vez de llenar el test de dobles.

## Tests de integración, aparte

Los que necesitan base de datos, red o la app desplegada no van con los unitarios ni bloquean el CI/CD:

- Python: `@pytest.mark.integration`, con la marca registrada en `pytest.ini`; los unitarios se lanzan con `-m "not integration"`.
- Node: carpeta `tests/integration/`, excluida del script `test:ci`.

Si el proyecto tiene ficheros `test_*.py` que son scripts contra servicios reales, márcalos o muévelos
antes de activar los tests en el CI/CD, o lo bloquearán.

## Antes de dar el cambio por terminado

1. Ejecuta los tests nuevos y después toda la batería unitaria.
2. Comprueba que el test nuevo detecta el problema: debe fallar sin el cambio.
3. Di al usuario cuántos pasan y, si falla alguno, cuál y por qué. Si algo no se ha podido probar, dilo.

No se borra, se salta ni se relaja un test para que pase. Si un test existente falla, o el cambio rompe
algo o el comportamiento esperado ha cambiado; en el segundo caso, confírmalo con el usuario antes de tocarlo.

Deja preparado el comando del CI/CD: script `test:ci` en `package.json`, o `scripts/ci-tests.sh` en Python.
