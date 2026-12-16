"""Tema claro y oscuro, selector por navegador, autoría y nombres del producto."""
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from acervo.context_processors import paleta
from acervo.models import Configuracion
from acervo.services import evidencias, exportador, paquete

CSS = Path(settings.BASE_DIR) / "acervo" / "static" / "acervo" / "css" / "acervo.css"


def _luminancia(hex_color: str) -> float:
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class TemaTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")

    def test_selector_y_tema_por_defecto(self):
        cfg = Configuracion.actual()
        cfg.tema = "oscuro"
        cfg.save()
        self.client.post(reverse("acervo:entrar"))
        r = self.client.get(reverse("acervo:inicio"))
        self.assertContains(r, 'data-tema="oscuro"')
        self.assertContains(r, 'data-tema-sistema="oscuro"')
        for opcion in ("auto", "claro", "oscuro"):
            self.assertContains(r, f'data-tema-opcion="{opcion}"')
        self.assertContains(r, 'localStorage.getItem("sgd-tema")')

    def test_todas_las_paginas_usan_el_mismo_tema(self):
        self.client.post(reverse("acervo:entrar"))
        paginas = [reverse("acervo:inicio"), reverse("acervo:bienvenida"), reverse("acervo:ingresar"),
                   reverse("acervo:recuperar_clave")]
        for url in paginas:
            html = self.client.get(url).content.decode("utf-8")
            self.assertIn("--primario-claro:", html, url)
            self.assertIn("--primario-noche:", html, url)
            self.assertIn('name="color-scheme"', html, url)
            # El comentario de la plantilla no se filtra a la página.
            self.assertNotIn("{#", html, url)
            self.assertNotIn("Tema y colores institucionales", html, url)

    def test_colores_derivados_para_el_tema_oscuro(self):
        cfg = Configuracion.actual()
        p = paleta(cfg)
        self.assertGreater(_luminancia(p["primario_claro"]), _luminancia(p["primario"]) + 0.25)
        self.assertLess(_luminancia(p["primario_noche"]), _luminancia(p["primario"]))
        self.assertGreater(_luminancia(p["acento_claro"]), _luminancia(p["acento"]) + 0.25)

    def test_css_del_tema_oscuro(self):
        css = CSS.read_text(encoding="utf-8")
        bloque = css[css.index(':root[data-tema="oscuro"] {'):]
        bloque = bloque[:bloque.index("}")]
        for var in ("--enlace", "--acento-texto", "--ok-texto", "--error-texto", "--riel", "--papel", "--superficie"):
            self.assertIn(var, bloque)
        self.assertIn('@media (prefers-color-scheme: dark)', css)
        # El texto sobre papel nunca usa el color institucional directo (ilegible en oscuro).
        self.assertIsNone(re.search(r"(?<![-\w])color: var\(--(primario|acento|ok|error|alerta)\)", css))
        impresion = css[css.index("@media print {"):]
        self.assertIn(":root, :root[data-tema]", impresion[:600])

    def test_catalogo_estatico_con_tema_oscuro_y_fecha_iso(self):
        html = exportador.catalogo_html().decode("utf-8")
        self.assertIn("prefers-color-scheme: dark", html)
        self.assertRegex(html, r"Generado el \d{4}-\d{2}-\d{2}\.")


class AutoriaTests(TestCase):
    def test_nombre_del_producto(self):
        self.assertEqual(settings.NOMBRE_PRODUCTO, "Cántaro")
        self.assertEqual(Configuracion.actual().nombre_sistema, "Cántaro")

    def test_nombre_en_plantilla(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from acervo.services import plantilla

        libro = load_workbook(BytesIO(plantilla.generar()))
        self.assertIn("Cántaro", libro.active["C2"].value)

    def test_ficha_dnda_y_acta_con_el_autor(self):
        cfg = evidencias.cargar()
        self.assertEqual(cfg["obra"]["autor"], "James Mosquera Rentería")
        self.assertIn("Instituto de Cultura de El Carmen de Viboral", cfg["obra"]["titular"])
        self.assertEqual(cfg["acta"]["entrega"], "James Mosquera Rentería")
        html = evidencias.ficha_dnda_html({"sha256": "0" * 64, "archivos": 1, "lineas": {".py": 1}}, cfg)
        self.assertIn("James Mosquera Rentería", html)
        self.assertIn("cesión", html)

    def test_sin_marcas_ajenas_en_lo_que_se_entrega(self):
        prohibido = re.compile("civi" + r"\s*" + "data", re.I)
        raiz = Path(settings.BASE_DIR)
        textos = (".py", ".html", ".css", ".js", ".md", ".json", ".txt", ".bat", ".sh", ".ino", ".service", ".cron")
        con_marca = []
        for p in paquete.archivos_proyecto(raiz):
            rel = p.relative_to(raiz).as_posix()
            if rel.startswith("vendor/") or p.suffix not in textos:
                continue
            if prohibido.search(p.read_text(encoding="utf-8", errors="ignore")):
                con_marca.append(rel)
        self.assertEqual(con_marca, [])
