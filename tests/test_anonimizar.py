"""Tests del script de anonimización. Todos los datos son inventados o de ejemplo público."""

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "plugins/base/skills/anonimizar-datos/scripts/anonimizar.py"
spec = importlib.util.spec_from_file_location("anonimizar", SCRIPT)
anon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(anon)


def limpiar(texto, terminos=()):
    return anon.anonimizar(texto, anon.Marcador(), terminos)


class Detectores(unittest.TestCase):
    def test_sustituye_cada_tipo(self):
        casos = {
            "ana.perez@ejemplo.com": "[EMAIL_1]",
            "ES91 2100 0418 4502 0005 1332": "[IBAN_1]",
            "ES9121000418450200051332": "[IBAN_1]",
            "GB82 WEST 1234 5698 7654 32": "[IBAN_1]",
            "4111 1111 1111 1111": "[TARJETA_1]",
            "12345678Z": "[DNI_1]",
            "12.345.678-Z": "[DNI_1]",
            "X1234567L": "[DNI_1]",
            "B12345678": "[CIF_1]",
            "612 345 678": "[TELEFONO_1]",
            "+34 612345678": "[TELEFONO_1]",
            "93 123 45 67": "[TELEFONO_1]",
            "612 34 56 78": "[TELEFONO_1]",
            "+44 20 7946 0958": "[TELEFONO_1]",
            "192.168.1.20": "[IP_1]",
        }
        for dato, marca in casos.items():
            with self.subTest(dato=dato):
                self.assertEqual(limpiar(f"antes {dato} después"), f"antes {marca} después")

    def test_seguridad_social_con_control_correcto(self):
        cuerpo = 28 * 100_000_000 + 12345678
        self.assertEqual(limpiar(f"nº 28/12345678/{cuerpo % 97:02d}."), "nº [SEG_SOCIAL_1].")

    def test_no_toca_lo_que_se_parece(self):
        for texto in ("Total: 1.234.567,89 euros", "pedido 1234567890123", "versión 1.2.3", "2026-03-12 10:15:00",
                      "importe 612345678,90", "IP no válida 999.1.1.1", "código 300.12.400.5",
                      "uuid 3f2504e0-4f89-41d3-9a0c-0305e82c3301",
                      "el 20260312 a las 10", "lodash@4.17.21", "20260312101500", "max_tokens: 4096", "son 12345678 y 87654321 e incluso más"):
            with self.subTest(texto=texto):
                self.assertEqual(limpiar(texto), texto)

    def test_espacios_y_guiones_de_word_y_pdf(self):
        self.assertEqual(limpiar("tel. 612\u00a0345\u00a0678, 12345678\u2011Z"), "tel. [TELEFONO_1], [DNI_1]")

    def test_contrasenas_con_separadores_dentro(self):
        for texto in ('{"password":"ab;c,d\'e fgh"}', "password=ab;c,defgh", "pwd: a{b}c[d]e", "API_KEY='x y z'"):
            with self.subTest(texto=texto):
                salida = limpiar(texto)
                self.assertIn("[CREDENCIAL_OCULTA]", salida)
                for resto in ("ab;", "fgh", "a{b", "d]e", "y z"):
                    self.assertNotIn(resto, salida)

    def test_credenciales_se_tapan_y_no_van_al_mapa(self):
        m = anon.Marcador()
        texto = 'password: "hunter2secreto"\nurl=postgres://app:claveSegura1@host/db\nAuthorization: Bearer abcdefghijklmnop'
        salida = anon.anonimizar(texto, m)
        for secreto in ("hunter2secreto", "claveSegura1", "abcdefghijklmnop"):
            self.assertNotIn(secreto, salida)
        self.assertEqual(m.mapa, {})
        self.assertIn("postgres://app:[CREDENCIAL_OCULTA]@host/db", salida)


class Coherencia(unittest.TestCase):
    def test_mismo_valor_misma_marca_aunque_cambie_el_formato(self):
        self.assertEqual(limpiar("12345678Z, 12.345.678-z y 87654321X"), "[DNI_1], [DNI_1] y [DNI_2]")
        self.assertEqual(limpiar("612345678 / +34 612 345 678"), "[TELEFONO_1] / [TELEFONO_1]")

    def test_el_mapa_existente_se_respeta(self):
        m = anon.Marcador({"[EMAIL_1]": "a@ejemplo.com"})
        self.assertEqual(anon.anonimizar("b@ejemplo.com a@ejemplo.com", m), "[EMAIL_2] [EMAIL_1]")

    def test_no_reutiliza_marcas_ya_escritas(self):
        self.assertEqual(limpiar("[EMAIL_1] y c@ejemplo.com"), "[EMAIL_1] y [EMAIL_2]")

    def test_ida_y_vuelta(self):
        texto = "Escribe a ana@ejemplo.com, DNI 12345678Z, tel. 612345678."
        m = anon.Marcador()
        limpio = anon.anonimizar(texto, m)
        self.assertNotIn("ana@", limpio)
        self.assertEqual(anon.restaurar(limpio, m.mapa), (texto, 0))

    def test_restaurar_avisa_de_marcas_desconocidas(self):
        self.assertEqual(anon.restaurar("[EMAIL_9]", {}), ("[EMAIL_9]", 1))


class ConFicheros(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        parche = mock.patch.object(Path, "home", return_value=self.dir / "casa")
        parche.start()
        self.addCleanup(parche.stop)

    def fichero(self, nombre, texto, codificacion="utf-8"):
        ruta = self.dir / nombre
        ruta.write_bytes(texto.encode(codificacion))
        return str(ruta)

    def ejecutar(self, *args):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            codigo = anon.main(list(args))
        return codigo, salida.getvalue()

    def test_terminos_con_variantes_acentos_y_sin_partir_palabras(self):
        t = self.fichero("t.txt", "# lista\nPERSONA: Ana Pérez | Ana\nCLIENTE: Acme Obras\n")
        terminos = anon.leer_terminos(Path(t))
        self.assertEqual(limpiar("ANA PEREZ y Ana, de acme  obras. Mañana, banana.", terminos),
                         "[PERSONA_1] y [PERSONA_1], de [CLIENTE_1]. Mañana, banana.")

    def test_linea_de_terminos_mal_escrita(self):
        with self.assertRaises(SystemExit) as e:
            anon.leer_terminos(Path(self.fichero("t.txt", "Luis Gil")))
        self.assertNotIn("Luis", str(e.exception))
        self.assertIn("línea 1", str(e.exception))

    def test_columnas_de_csv(self):
        csv = self.fichero("d.csv", "Nombre;Teléfono;Importe\nLuis Gil;n/d;10,5\nEva Sanz;612345678;7\nLuis Gil;;3\n")
        fin = self.dir / "fin.csv"
        _, texto = self.ejecutar("limpiar", csv, str(fin), "--columnas", "nombre")
        self.assertEqual(fin.read_text(encoding="utf-8"),
                         "Nombre;Teléfono;Importe\n[NOMBRE_1];n/d;10,5\n[NOMBRE_2];[TELEFONO_1];7\n[NOMBRE_1];;3\n")
        self.assertNotIn("Luis", texto)

    def test_columna_inexistente(self):
        with self.assertRaises(SystemExit) as e:
            self.ejecutar("limpiar", self.fichero("d.csv", "Luis Gil;b\n1;2\n"), str(self.dir / "x"),
                          "--columnas", "c")
        self.assertNotIn("Luis", str(e.exception))  # un CSV sin cabecera no debe filtrar su primera fila

    def test_la_pantalla_nunca_muestra_datos(self):
        f = self.fichero("log.txt", "ok\nusuario ana@ejemplo.com 12345678Z\n")
        codigo, texto = self.ejecutar("revisar", f)
        self.assertEqual(codigo, 1)
        self.assertIn("EMAIL: 1 (líneas 2)", texto)
        _, texto2 = self.ejecutar("limpiar", f, str(self.dir / "fin.txt"))
        for dato in ("ana@ejemplo.com", "12345678Z"):
            self.assertNotIn(dato, texto + texto2)
        self.assertEqual(self.ejecutar("revisar", str(self.dir / "fin.txt"))[0], 0)

    def test_limpiar_y_restaurar_con_el_mapa_por_defecto(self):
        f = self.fichero("log.txt", "señor ana@ejemplo.com", "cp1252")
        self.ejecutar("limpiar", f, str(self.dir / "fin.txt"))
        mapa = self.dir / "casa/.anonimizar/log.txt.json"
        self.assertEqual(json.loads(mapa.read_text(encoding="utf-8")), {"[EMAIL_1]": "ana@ejemplo.com"})
        self.ejecutar("restaurar", str(self.dir / "fin.txt"), str(self.dir / "real.txt"), "--mapa", str(mapa))
        self.assertEqual((self.dir / "real.txt").read_text(encoding="utf-8"), "señor ana@ejemplo.com")

    def test_rechaza_mapa_en_un_repositorio(self):
        (self.dir / "repo/.git").mkdir(parents=True)
        with self.assertRaises(SystemExit):
            self.ejecutar("limpiar", self.fichero("a.txt", "x"), str(self.dir / "b.txt"),
                          "--mapa", str(self.dir / "repo/mapa.json"))
        self.assertFalse((self.dir / "b.txt").exists())

    def test_rechaza_binarios_y_sobrescribir_la_entrada(self):
        pdf = self.fichero("a.pdf", "%PDF-1.7")
        with self.assertRaises(SystemExit):
            self.ejecutar("revisar", pdf)
        f = self.fichero("a.txt", "x")
        with self.assertRaises(SystemExit):
            self.ejecutar("limpiar", f, f)


if __name__ == "__main__":
    unittest.main()
