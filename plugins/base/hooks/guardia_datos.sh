#!/bin/sh
# Busca un Python que funcione de verdad: en Windows, python y python3 pueden ser accesos a la Store.
guion="$(dirname "$0")/guardia_datos.py"
for python in "py -3" python3 python; do
  if $python -c "" >/dev/null 2>&1; then
    exec $python -B "$guion"
  fi
done
echo "AVISO: no hay Python, así que los datos personales NO se están anonimizando." >&2
exit 1
