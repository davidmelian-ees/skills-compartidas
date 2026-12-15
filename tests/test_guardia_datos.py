"""Tests de los hooks que anonimizan antes de enviar a la IA. Todos los datos son inventados."""

import importlib.util
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guardia_datos", RAIZ / "plugins/base/hooks/guardia_datos.py")
guardia = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guardia)


class ConCasa(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for p in (mock.patch.object(Path, "home", return_value=self.dir / "casa"),
                  mock.patch.dict(os.environ, {"ANONIMIZAR_DATOS": ""})):
            p.start()
            self.addCleanup(p.stop)

    def fichero(self, nombre, texto):
        ruta = self.dir / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
        return ruta

    def evento(self, tipo, **campos):
        return guardia.procesar({"hook_event_name": tipo, "session_id": "s1", "cwd": str(self.dir), **campos})

    def bash(self, stdout, **extra):
        return self.evento("PostToolUse", tool_name="Bash", tool_response={
            "stdout": stdout, "stderr": "", "interrupted": False, "isImage": False}, **extra)


class Resultados(ConCasa):
    def test_sustituye_y_conserva_la_forma(self):
        r = self.bash("ana@acme.com;12345678Z;612345678")
        self.assertEqual(r["hookSpecificOutput"]["updatedToolOutput"], {
            "stdout": "[EMAIL_1];[DNI_1];[TELEFONO_1]", "stderr": "", "interrupted": False, "isImage": False})
        self.assertNotIn("ana@acme.com", json.dumps(r))

    def test_lectura_no_toca_la_ruta(self):
        r = self.evento("PostToolUse", tool_name="Read", tool_response={
            "type": "text", "file": {"filePath": "C:/ana@acme.com/a.txt", "content": "ana@acme.com", "numLines": 1}})
        self.assertEqual(r["hookSpecificOutput"]["updatedToolOutput"]["file"],
                         {"filePath": "C:/ana@acme.com/a.txt", "content": "[EMAIL_1]", "numLines": 1})

    def test_no_interviene_en_salidas_normales(self):
        for texto in ("-rw-r--r-- 1 u g 612345678 mar 12 10:15 copia.zip", "lodash@4.17.21 react@18.2.0",
                      "origin git@github.com:equipo/repo.git", "demo@ejemplo.com x@example.org", "1773309300000",
                      "20260312101500", "commit 12345678a", "token = obtenerToken()", "servidor 10.0.0.12",
                      "Co: 1+noreply <49699333+bot@users.noreply.github.com>"):
            with self.subTest(texto=texto):
                self.assertIsNone(self.bash(texto))

    def test_telefono_sin_separadores_si_hay_contexto(self):
        self.assertIsNotNone(self.bash("Teléfono\n612345678"))
        self.assertIsNotNone(self.bash("llamar al 612 345 678"))

    def test_misma_marca_en_toda_la_sesion(self):
        self.bash("ana@acme.com")
        r = self.bash("eva@acme.com ana@acme.com")
        self.assertEqual(r["hookSpecificOutput"]["updatedToolOutput"]["stdout"], "[EMAIL_2] [EMAIL_1]")

    def test_terminos_propios(self):
        self.fichero("casa/.anonimizar/terminos.txt", "PERSONA: Luis Gil | L. Gil\n")
        r = self.bash("Lo firma luis gil")
        self.assertEqual(r["hookSpecificOutput"]["updatedToolOutput"]["stdout"], "Lo firma [PERSONA_1]")

    def test_herramientas_en_paralelo_no_repiten_marca(self):
        hilos = [threading.Thread(target=self.bash, args=(f"u{i}@acme.com",)) for i in range(12)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        mapa = json.loads(guardia.ruta_mapa("s1").read_text(encoding="utf-8"))
        self.assertEqual(sorted(mapa.values()), sorted(f"u{i}@acme.com" for i in range(12)))

    def test_si_falla_no_se_envia_el_resultado(self):
        with mock.patch.object(guardia, "detectar", side_effect=ValueError("ana@acme.com")):
            r = self.bash("ana@acme.com")
        self.assertNotIn("ana@acme.com", json.dumps(r))
        self.assertIn("Resultado oculto", r["hookSpecificOutput"]["updatedToolOutput"]["stdout"])


class ComandosFallidos(ConCasa):
    def test_avisa_sin_repetir_los_datos(self):
        r = self.evento("PostToolUseFailure", tool_name="Bash", error="Exit code 1\nana@acme.com")
        self.assertIn("sin anonimizar", r["systemMessage"])
        self.assertNotIn("ana@acme.com", json.dumps(r))
        self.assertIsNone(self.evento("PostToolUseFailure", tool_name="Bash", error="Exit code 1\nno existe"))


class Mensajes(ConCasa):
    def test_frena_y_devuelve_la_version_limpia(self):
        r = self.evento("UserPromptSubmit", prompt="Escribe a ana@acme.com")
        self.assertEqual(r["decision"], "block")
        self.assertTrue(r["hookSpecificOutput"]["suppressOriginalPrompt"])
        self.assertIn("Escribe a [EMAIL_1]", r["reason"])
        self.assertIsNone(self.evento("UserPromptSubmit", prompt="Escribe a [EMAIL_1]"))

    def test_mencion_de_fichero_con_datos(self):
        self.fichero("datos.csv", "nombre;dni\nx;12345678Z\n")
        self.fichero("limpio.csv", "a;b\n1;2\n")
        r = self.evento("UserPromptSubmit", prompt="resume @datos.csv, por favor")
        self.assertIn("datos.csv lleva datos personales", r["reason"])
        for prompt in ("resume @limpio.csv", "resume datos.csv", "usa @anthropic-ai/sdk"):
            self.assertIsNone(self.evento("UserPromptSubmit", prompt=prompt))

    def test_borra_solo_los_mapas_de_sesion_viejos(self):
        viejo = self.fichero("casa/.anonimizar/sesion-vieja.json", "{}")
        otro = self.fichero("casa/.anonimizar/datos.csv.json", "{}")
        hace_mucho = time.time() - 40 * 86400
        for f in (viejo, otro):
            os.utime(f, (hace_mucho, hace_mucho))
        self.evento("UserPromptSubmit", prompt="hola")
        self.assertFalse(viejo.exists())
        self.assertTrue(otro.exists())


class Escrituras(ConCasa):
    def test_una_marca_no_pisa_el_dato_real(self):
        f = self.fichero("config.txt", "aviso=ana@acme.com\n")
        self.bash("aviso=ana@acme.com")
        r = self.evento("PreToolUse", tool_name="Write", tool_input={"file_path": str(f), "content": "aviso=[EMAIL_1]"})
        self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny")
        casos = [{"file_path": str(self.dir / "nuevo.txt"), "content": "[EMAIL_1]"},
                 {"file_path": str(f), "old_string": "aviso", "new_string": "alerta"},
                 {"file_path": str(f), "content": "lista[A_1]"}]
        for entrada in casos:
            self.assertIsNone(self.evento("PreToolUse", tool_name="Edit", tool_input=entrada))

    def test_no_se_leen_los_mapas(self):
        self.bash("ana@acme.com")
        r = self.evento("PreToolUse", tool_name="Read", tool_input={"file_path": str(guardia.ruta_mapa("s1"))})
        self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny")


class Copilot(ConCasa):
    """Copilot CLI lee el mismo hooks.json y envía estos campos (comprobado en la 1.0.85)."""

    def setUp(self):
        super().setUp()
        p = mock.patch.dict(os.environ, {"COPILOT_CLI": "1"})
        p.start()
        self.addCleanup(p.stop)

    def test_sustituye_el_resultado(self):
        r = self.evento("PostToolUse", tool_name="Bash", tool_input={"command": "Get-Content a.csv"},
                        tool_result={"result_type": "success", "text_result_for_llm": "x;ana@acme.com;12345678Z"})
        self.assertEqual(r["modifiedResult"], {"resultType": "success", "textResultForLlm": "x;[EMAIL_1];[DNI_1]"})
        self.assertIn("marcas", r["additionalContext"])
        self.assertNotIn("hookSpecificOutput", r)
        self.assertIsNone(self.evento("PostToolUse", tool_name="Read",
                                      tool_result={"result_type": "success", "text_result_for_llm": "hola"}))

    def test_reescribe_el_mensaje_en_vez_de_frenarlo(self):
        r = self.evento("UserPromptSubmit", prompt="Escribe a ana@acme.com")
        self.assertEqual(r, {"modifiedPrompt": "Escribe a [EMAIL_1]"})

    def test_mencion_con_datos_se_frena(self):
        self.fichero("datos.csv", "x;12345678Z\n")
        self.assertEqual(self.evento("UserPromptSubmit", prompt="resume @datos.csv")["decision"], "block")

    def test_deniega_con_sus_campos(self):
        f = self.fichero("config.txt", "aviso=ana@acme.com\n")
        self.evento("PostToolUse", tool_name="Read", tool_result={"text_result_for_llm": "ana@acme.com"})
        r = self.evento("PreToolUse", tool_name="Edit",
                        tool_input={"path": str(f), "old_str": "aviso=[EMAIL_1]", "new_str": "x=[EMAIL_1]"})
        self.assertEqual(r["permissionDecision"], "deny")
        r = self.evento("PreToolUse", tool_name="Read", tool_input={"path": str(guardia.ruta_mapa("s1"))})
        self.assertEqual(r["permissionDecision"], "deny")

    def test_si_falla_oculta_el_resultado(self):
        with mock.patch.object(guardia, "detectar", side_effect=ValueError("x")):
            r = self.evento("PostToolUse", tool_name="Bash", tool_result={"text_result_for_llm": "ana@acme.com"})
        self.assertIn("Resultado oculto", r["modifiedResult"]["textResultForLlm"])


class ModeloLocal(ConCasa):
    def test_se_desactiva_de_forma_explicita(self):
        with mock.patch.dict(os.environ, {"ANONIMIZAR_DATOS": "no"}):
            self.assertIsNone(self.bash("ana@acme.com"))
            self.assertIsNone(self.evento("UserPromptSubmit", prompt="ana@acme.com"))

    def test_una_url_local_no_basta(self):
        # Puede ser un proxy que reenvía a un modelo en la nube.
        with mock.patch.dict(os.environ, {"ANTHROPIC_BASE_URL": "http://localhost:4000"}):
            self.assertIsNotNone(self.bash("ana@acme.com"))


if __name__ == "__main__":
    unittest.main()
