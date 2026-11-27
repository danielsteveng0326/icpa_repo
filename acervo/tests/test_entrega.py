"""Bloque C: prueba de restauración, paquete de instalación, evidencias PRO-SEG-01 y licencias."""
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings
from django.db import connections
from django.test import SimpleTestCase, TransactionTestCase, override_settings

from acervo.models import Configuracion, EventoAuditoria, Nivel, UnidadDescripcion
from acervo.services import evidencias, licencias, paquete, respaldo
from acervo.services.importador import importar_matriz

from .test_sistema import crear_matriz_minima


def _cargar_verificador():
    ruta = Path(settings.BASE_DIR) / "scripts" / "verificar_paquete.py"
    spec = importlib.util.spec_from_file_location("verificar_paquete", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class ConTemporal(TransactionTestCase):
    """Respaldos, exportes y evidencias van a una carpeta temporal, nunca a la instancia real."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.ajuste = override_settings(SGD_RESPALDOS_DIR=str(self.tmp / "internos"),
                                        SGD_EXPORTES_DIR=str(self.tmp / "exportes"))
        self.ajuste.enable()
        self.cfg = Configuracion.actual()
        self.cfg.ruta_respaldo = str(self.tmp / "externo")
        self.cfg.save()

    def tearDown(self):
        self.ajuste.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)


class PruebaRestauracionTests(ConTemporal):
    def setUp(self):
        super().setUp()
        fondo = UnidadDescripcion.objects.create(nivel=Nivel.FONDO, titulo="Fondo de prueba")
        for i in range(25):
            UnidadDescripcion.objects.create(nivel=Nivel.UNIDAD, titulo=f"Unidad {i}", padre=fondo, fondo=fondo)

    def test_restaura_aparte_sin_tocar_la_base_viva(self):
        antes = UnidadDescripcion.objects.count()
        base_viva = connections["default"].settings_dict["NAME"]
        informe = respaldo.probar_restauracion(ronda=1)
        self.assertTrue(informe["ok"], informe["comprobaciones"])
        self.assertEqual(len(informe["comprobaciones"]), 7)
        self.assertTrue(informe["respaldo_creado_para_la_prueba"])
        self.assertEqual(informe["ronda"], 1)
        # La base viva sigue igual y el alias temporal desapareció.
        self.assertEqual(UnidadDescripcion.objects.count(), antes)
        self.assertEqual(connections["default"].settings_dict["NAME"], base_viva)
        self.assertNotIn(respaldo.ALIAS_PRUEBA, connections.databases)
        # Informe en JSON y HTML en la carpeta de evidencias, y evento en la bitácora.
        html = Path(informe["informe_html"])
        self.assertTrue(html.exists())
        self.assertTrue(html.with_suffix(".json").exists())
        self.assertTrue(str(html).startswith(str(self.tmp)))
        self.assertIn("los datos en uso no se tocaron", html.read_text(encoding="utf-8"))
        evento = EventoAuditoria.objects.filter(accion="prueba_restauracion").latest("id")
        self.assertEqual(evento.datos["ronda"], 1)
        self.assertTrue(evento.datos["ok"])
        self.assertEqual(respaldo.historial_pruebas()[0]["ronda"], 1)

    def test_desde_la_pagina_de_respaldos(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse

        admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        url = reverse("acervo:respaldos")
        self.assertEqual(self.client.post(url, {"accion": "probar", "ronda": "2"}).status_code, 302)  # sin sesión
        self.assertFalse(EventoAuditoria.objects.filter(accion="prueba_restauracion").exists())
        self.client.force_login(admin)
        r = self.client.post(url, {"accion": "probar", "ronda": "2", "nombre": ""}, follow=True)
        self.assertContains(r, "Prueba de restauración correcta")
        self.assertContains(r, "Ronda 2 · al cierre")
        evento = EventoAuditoria.objects.filter(accion="prueba_restauracion").latest("id")
        self.assertEqual(evento.usuario, "administrador")
        self.assertEqual(evento.datos["ronda"], 2)

    def test_respaldo_alterado_falla(self):
        ruta = respaldo.crear_respaldo(self.cfg)
        malo = self.tmp / "alterado.zip"
        with zipfile.ZipFile(ruta) as z, zipfile.ZipFile(malo, "w") as w:
            for n in z.namelist():
                datos = z.read(n)
                if n == "acervo.sqlite3":
                    datos = datos[:-10] + b"0123456789"
                w.writestr(n, datos)
        informe = respaldo.probar_restauracion(ruta=malo, ronda=2)
        self.assertFalse(informe["ok"])
        self.assertFalse(informe["comprobaciones"][0]["ok"])
        self.assertFalse(EventoAuditoria.objects.filter(accion="prueba_restauracion").latest("id").datos["ok"])


class PaqueteTests(SimpleTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.raiz = self.tmp / "proyecto"
        for rel, texto in {
            "manage.py": "print('hola')\n", "acervo/modulo.py": "x = 1\n", "docs/01.md": "# Manual\n",
            "vendor/paquete/__init__.py": "", "instancia/secret.key": "secreto", "instancia/acervo.sqlite3": "base",
            ".git/config": "[core]", "acervo/__pycache__/modulo.cpython-312.pyc": "bin", "CLAUDE.md": "interno",
            "propuestas/requisitos.md": "interno", "acervo/registro.log": "log", ".gitignore": "instancia/",
        }.items():
            p = self.raiz / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(texto, encoding="utf-8")
        self.embebido = self.tmp / "python-3.12.10-embed-amd64.zip"
        with zipfile.ZipFile(self.embebido, "w") as z:
            z.writestr("python.exe", b"MZ")
            z.writestr("python312._pth", "python312.zip\r\n.\r\n#import site\r\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _armar(self):
        m = paquete.empaquetar(self.tmp / "salida", self.embebido, raiz=self.raiz)
        destino = self.tmp / "descomprimido"
        with zipfile.ZipFile(m["ruta"]) as z:
            z.extractall(destino)
            nombres = z.namelist()
        return m, destino / Path(m["ruta"]).stem, nombres

    def test_excluye_lo_privado_e_incluye_lo_necesario(self):
        m, carpeta, nombres = self._armar()
        relativos = {n.split("/", 1)[1] for n in nombres}
        for privado in ("instancia/secret.key", "instancia/acervo.sqlite3", ".git/config", "CLAUDE.md",
                        "propuestas/requisitos.md", "acervo/registro.log", ".gitignore",
                        "acervo/__pycache__/modulo.cpython-312.pyc"):
            self.assertNotIn(privado, relativos)
        for necesario in ("manage.py", "acervo/modulo.py", "docs/01.md", "vendor/paquete/__init__.py",
                          "python/python.exe", "SHA256SUMS.txt", "MANIFIESTO.json", "LEEME_INSTALACION.txt"):
            self.assertIn(necesario, relativos)
        self.assertEqual(m["python_incluido"], "python312")
        pth = (carpeta / "python" / "python312._pth").read_text(encoding="utf-8").splitlines()
        self.assertIn("..", pth)
        self.assertIn("..\\vendor", pth)
        manifiesto = json.loads((carpeta / "MANIFIESTO.json").read_text(encoding="utf-8"))
        self.assertEqual(manifiesto["version"], settings.VERSION)
        self.assertEqual(m["sha256"], hashlib.sha256(Path(m["ruta"]).read_bytes()).hexdigest())

    def test_sha256sums_verifica_y_detecta_alteraciones(self):
        _, carpeta, _ = self._armar()
        verificador = _cargar_verificador()
        total, faltan, distintos = verificador.verificar(carpeta)
        self.assertEqual((faltan, distintos), ([], []))
        self.assertEqual(total, 6)  # 4 del proyecto + 2 del Python portable
        (carpeta / "acervo" / "modulo.py").write_text("x = 2\n", encoding="utf-8")
        (carpeta / "docs" / "01.md").unlink()
        total, faltan, distintos = verificador.verificar(carpeta)
        self.assertEqual(faltan, ["docs/01.md"])
        self.assertEqual(distintos, ["acervo/modulo.py"])

    def test_paquete_del_proyecto_real_no_lleva_la_instancia(self):
        rels = {p.relative_to(settings.BASE_DIR).as_posix() for p in paquete.archivos_proyecto()}
        self.assertIn("servidor.py", rels)
        self.assertIn("scripts/verificar_paquete.py", rels)
        self.assertFalse(any(r.startswith(("instancia/", ".git/", "propuestas/")) for r in rels))
        self.assertNotIn("CLAUDE.md", rels)


class LicenciasTests(SimpleTestCase):
    def test_terceros_lista_todo_vendor(self):
        paquetes = sorted(p.name.split("-")[0].lower() for p in (Path(settings.BASE_DIR) / "vendor").glob("*.dist-info"))
        terceros = licencias.terceros()
        self.assertEqual(len(terceros), len(paquetes))
        self.assertGreaterEqual(len(terceros), 11)
        for t in terceros:
            self.assertTrue(t["version"], t)
            self.assertTrue(t["licencia"], t)
        md = licencias.terceros_md()
        for nombre in ("Django", "openpyxl", "segno", "waitress", "Bitter", "Atkinson Hyperlegible"):
            self.assertIn(nombre, md)

    def test_borradores_de_licencia(self):
        carpeta = Path(settings.BASE_DIR) / "licencias"
        agpl = (carpeta / "AGPL-3.0.txt").read_text(encoding="utf-8")
        self.assertIn("GNU AFFERO GENERAL PUBLIC LICENSE", agpl)
        self.assertIn("END OF TERMS AND CONDITIONS", agpl)
        cesion = (carpeta / "CESION-DE-DERECHOS_borrador.md").read_text(encoding="utf-8")
        self.assertIn("revisión jurídica", cesion)
        self.assertIn("James Mosquera Rentería", cesion)
        self.assertIn("Instituto de Cultura de El Carmen de Viboral", cesion)
        self.assertFalse((carpeta / "ESCENARIO-A_uso-institucional.md").exists())


class EvidenciasTests(ConTemporal):
    def setUp(self):
        super().setUp()
        matriz = self.tmp / "matriz.xlsx"
        crear_matriz_minima(matriz)
        importar_matriz(matriz)

    def test_nombre_segun_configuracion(self):
        cfg = evidencias.cargar()
        self.assertEqual(evidencias.nombre(cfg, "modelo", "html", "2026-12-13"),
                         f"2026-12-13_ACT-058_MOD_MODELO-DE-DATOS_{cfg['responsable']['iniciales']}_V01.html")
        self.assertEqual(evidencias.nombre(cfg, "acta", "html", "2026-12-13", "2"),
                         f"2026-12-13_ACT-161_ACTA_ACTA-DE-ENTREGA_{cfg['responsable']['iniciales']}_V02.html")
        cfg = {**cfg, "responsable": {**cfg["responsable"], "iniciales": "XY"}}
        self.assertTrue(evidencias.nombre(cfg, "respaldo", "zip", "2026-12-13").endswith("_RES_RESPALDO-BASE-DE-DATOS_XY_V01.zip"))

    def test_generar_evidencias(self):
        respaldo.probar_restauracion(ronda=1)
        r = evidencias.generar(fecha="2026-12-13", usuario="prueba")
        carpeta = r["carpeta"]
        self.assertTrue(str(carpeta).startswith(str(self.tmp)))
        nombres = sorted(p.name for p in carpeta.iterdir())
        patron = re.compile(r"^2026-12-13_ACT-\d{3}_[A-Z]+_[A-Z0-9-]+_[A-Z]{2,3}_V\d{2}\.(html|xlsx|xml|zip|csv|txt)$")
        for n in nombres:
            self.assertRegex(n, patron)
        tipos = {n.split("_")[2] for n in nombres}
        self.assertTrue({"MOD", "DIC", "VER", "REG", "MAN", "FIC", "INS", "RES", "ANX", "ACTA", "IND"} <= tipos)
        self.assertIn("2026-12-13_ACT-071_RES_PRUEBA-DE-RESTAURACION-RONDA-1_JM_V01.html", nombres)
        self.assertNotIn("2026-12-13_ACT-071_RES_PRUEBA-DE-RESTAURACION-RONDA-2_JM_V01.html", nombres)

        # El índice trae la huella correcta de cada evidencia (menos la suya).
        indice = next(carpeta.glob("*_IND_*.csv"))
        filas = list(csv.DictReader(indice.read_text(encoding="utf-8-sig").splitlines()))
        self.assertEqual(len(filas), len(nombres) - 2)
        for f in filas:
            self.assertEqual(hashlib.sha256((carpeta / f["archivo"]).read_bytes()).hexdigest(), f["sha256"])

        # Documentos autocontenidos: nada se carga de la red.
        externo = re.compile(r"""(?:src|href)\s*=\s*["']?(?:https?:)?//|url\(\s*["']?https?:|@import""", re.I)
        for html in carpeta.glob("*.html"):
            self.assertIsNone(externo.search(html.read_text(encoding="utf-8")), html.name)

        acta = next(carpeta.glob("*_ACTA_*.html")).read_text(encoding="utf-8")
        cfg = evidencias.cargar()
        self.assertIn(cfg["acta"]["recibe"], acta)
        self.assertIn(cfg["acta"]["entrega"], acta)
        self.assertIn("Parcial · falta la ronda 2", acta)
        modelo = next(carpeta.glob("*_MOD_*.html")).read_text(encoding="utf-8")
        self.assertIn("<svg", modelo)
        self.assertIn("UnidadDescripcion", modelo)
        self.assertTrue(EventoAuditoria.objects.filter(accion="evidencias").exists())
        self.assertTrue(r["resumen"]["respaldo"]["ok"])
