"""Hook de Claude Code para las herramientas mcp__local-ai__*.

- PreToolUse: avisa al usuario de que se delega en la IA local.
- PostToolUse: avisa con tiempo y tokens locales, y registra el uso en
  ~/.claude/local-ai-usage.csv para ver la evolución.
"""

import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

LOG = Path.home() / ".claude" / "local-ai-usage.csv"
STATS_RE = re.compile(r"\[([\w.:/\-]+)\s*·\s*([\d.]+)s\s*·\s*in (\S+) / out (\S+) tokens locales\]")


def target(tool_input: dict) -> str:
    for key in ("ruta", "ruta_salida", "rutas", "rutas_entrada", "repo"):
        val = tool_input.get(key)
        if val:
            vals = val if isinstance(val, list) else [val]
            names = [Path(str(v)).name or str(v) for v in vals]
            return ", ".join(names[:3]) + (f" (+{len(names) - 3})" if len(names) > 3 else "")
    return "-"


def main() -> None:
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    event = data.get("hook_event_name", "")
    tool = data.get("tool_name", "").split("__")[-1]
    what = target(data.get("tool_input") or {})

    if event == "PreToolUse":
        msg = f"🤖 IA local → {tool} · {what} · trabajando (puede tardar unos minutos)…"
    else:
        response = json.dumps(data.get("tool_response"), ensure_ascii=False)
        m = STATS_RE.search(response.replace("\\u00b7", "·"))
        status = "RECHAZADO" if "RECHAZADO" in response else ("ERROR" if "NO disponible" in response else "OK")
        if m:
            model, secs, tin, tout = m.groups()
            msg = (f"✅ IA local terminó · {tool} · {what} · {status} · {float(secs):.0f}s · "
                   f"{tin} tokens entrada / {tout} salida (locales, 0 de Claude)")
        else:
            model, secs, tin, tout = "-", "", "", ""
            msg = f"ℹ️ IA local · {tool} · {what} · {status}"
        try:
            new = not LOG.exists()
            with LOG.open("a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["fecha", "herramienta", "objetivo", "estado", "modelo",
                                "segundos", "tokens_entrada", "tokens_salida", "cwd"])
                w.writerow([datetime.now().isoformat(timespec="seconds"), tool, what, status,
                            model.strip(), secs, tin, tout, data.get("cwd", "")])
        except OSError:
            pass

    print(json.dumps({"systemMessage": msg, "suppressOutput": True}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as e:  # un hook nunca debe romper la sesión
        print(json.dumps({"systemMessage": f"(hook IA local: {e})"}))
