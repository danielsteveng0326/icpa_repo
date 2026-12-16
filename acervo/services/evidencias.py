"""Evidencias del protocolo PRO-SEG-01 y acta de entrega (requisitos v2, RNF-06; actividad 16.1).

`generar()` deja en instancia/exportes/evidencias/<fecha>/ los archivos que pide el
protocolo, con el nombre AAAA-MM-DD_ACT-###_TIPO_DESCRIPCION_XX_V##.ext definido en
datos/evidencias.json (editable): modelo y diccionario de datos, notas de versión,
registro de pruebas, manuales, instrumentos, respaldo, pruebas de restauración, anexo
del PGD, ficha para el registro en la DNDA, acta de entrega e índice con la huella
SHA-256 de cada archivo. Los HTML son autocontenidos y se imprimen a PDF desde el navegador.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import platform
import shutil
import sqlite3
import subprocess
import sys
from datetime import date
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.utils.html import escape

from . import auditoria, documentos

RUTA_CONFIG = Path(settings.BASE_DIR) / "datos" / "evidencias.json"
DOCS = Path(settings.SGD_DOCS_DIR)

ENTREGABLES = [
    ("5.8", "Sistema de Gestión de Archivo de los 8 ml, de fondo a unidad",
     ["modelo", "diccionario", "version", "registro_pruebas", "salida_pruebas", "manual_uso", "manual_tecnico"]),
    ("5.6", "Cuadro de Clasificación Documental (CCD)", ["ccd"]),
    ("5.1", "Inventario documental (FUID) físico y digital", ["fuid"]),
    ("3.2", "Banco terminológico (BANTER) digital", ["banter"]),
    ("5.7", "Tabla de Control de Acceso (TCA) y protocolo de acceso", ["tca"]),
    ("7", "Sistema de consulta de acceso libre, «como ICA-AtoM»", ["catalogo", "ead", "manual_uso"]),
    ("7.1", "Respaldo en disco externo, probado dos veces", ["respaldo", "prueba_restauracion_1", "prueba_restauracion_2"]),
    ("16.1", "Base respaldada y Plan de Gestión Documental", ["respaldo", "anexo_pgd"]),
]

PENDIENTES_EN_SITIO = [
    "Verificación de 15 minutos de la estantería: cajas de los cuerpos 1 y 2 y que el cuerpo 1 sea el de la izquierda "
    "(se registra en Estantería → Recorrido digital).",
    "Instalación con el paquete en el servidor HP ProLiant con Windows Server 2012 R2 y medición del tiempo (RNF-03).",
    "Respaldo en el disco duro externo definitivo, configurado como destino en Respaldos.",
    "Segunda prueba de restauración al cierre (ronda 2), si aún no consta en este paquete.",
    "Matrices de Juzgado y Tesorería en su versión vigente (pregunta 8.8).",
    "Decisiones para el acta: un fondo o tres en el CCD (8.3) y codificación del CCD (8.4).",
    "Firma de la cesión de derechos patrimoniales del autor al Instituto (borrador en licencias/) y registro en la DNDA.",
    "Cableado y recorrido de la tira LED cuando se instale (fase futura).",
]


# ---------------------------------------------------------------------------
# Configuración y nombres
# ---------------------------------------------------------------------------
# Un manual por rol (MAN-01 a MAN-04), con la misma estructura ejecutiva.
MANUALES_EVIDENCIA = [
    ("manual_consulta", "MAN-01_consulta-libre.md"),
    ("manual_descriptor", "MAN-02_descriptor.md"),
    ("manual_administrador", "MAN-03_administrador.md"),
    ("manual_desarrollador", "MAN-04_desarrollador.md"),
]

def cargar() -> dict:
    return json.loads(RUTA_CONFIG.read_text(encoding="utf-8"))


def _version(cfg: dict, version: str | None) -> str:
    v = (version or cfg.get("version_documento") or "V01").upper()
    if v.isdigit():
        v = f"V{int(v):02d}"
    return v if v.startswith("V") else f"V{v}"


def nombre(cfg: dict, clave: str, extension: str, fecha: str, version: str | None = None) -> str:
    e = next(x for x in cfg["evidencias"] if x["clave"] == clave)
    actividad = cfg["actividades"].get(e["actividad"], e["actividad"].replace(".", "").zfill(3))
    return (f"{fecha}_ACT-{actividad}_{e['tipo']}_{e['descripcion']}_{cfg['responsable']['iniciales']}_"
            f"{_version(cfg, version)}.{extension}")


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def huella_codigo() -> dict:
    """Huella del código fuente propio (sin vendor/): SHA-256 sobre la lista ordenada de huellas por archivo."""
    from .paquete import archivos_proyecto

    raiz = Path(settings.BASE_DIR)
    lineas, lenguajes = [], {}
    for p in archivos_proyecto(raiz):
        rel = p.relative_to(raiz).as_posix()
        if rel.startswith("vendor/") or p.suffix in (".xlsx", ".woff2"):
            continue
        lineas.append(f"{sha256(p)}  {rel}")
        if p.suffix in (".py", ".html", ".css", ".js", ".md", ".ino", ".json"):
            try:
                n = sum(1 for _ in p.open(encoding="utf-8", errors="ignore"))
            except OSError:
                n = 0
            lenguajes[p.suffix] = lenguajes.get(p.suffix, 0) + n
    texto = "\n".join(lineas) + "\n"
    return {"sha256": hashlib.sha256(texto.encode("utf-8")).hexdigest(), "archivos": len(lineas), "lineas": lenguajes}


# ---------------------------------------------------------------------------
# Documentos
# ---------------------------------------------------------------------------
ORDEN_MODELOS = ["Deposito", "Estante", "Cuerpo", "Caja", "UnidadDescripcion", "PuntoAcceso", "ObjetoDigital",
                 "Consulta", "Termino", "LoteImportacion", "EventoAuditoria", "Configuracion"]


def _borde(caja: dict, hacia: dict, ancho: int, margen: float = 0) -> tuple[float, float]:
    """Punto del borde de `caja` en la recta que une su centro con el de `hacia` (para que la flecha se vea)."""
    cx, cy = caja["x"] + ancho / 2, caja["y"] + caja["alto"] / 2
    dx = hacia["x"] + ancho / 2 - cx
    dy = hacia["y"] + hacia["alto"] / 2 - cy
    if not dx and not dy:
        return cx, cy
    t = min((ancho / 2 + margen) / abs(dx) if dx else float("inf"),
            (caja["alto"] / 2 + margen) / abs(dy) if dy else float("inf"))
    return cx + dx * t, cy + dy * t


def modelo_svg() -> tuple[str, list[tuple[str, str, str]]]:
    """Diagrama de entidades y relaciones del modelo de datos, en SVG generado del propio modelo."""
    modelos = {m.__name__: m for m in apps.get_app_config("acervo").get_models()}
    nombres = [n for n in ORDEN_MODELOS if n in modelos] + [n for n in modelos if n not in ORDEN_MODELOS]
    ancho, alto_linea, columnas, sep_x, sep_y = 230, 15, 4, 40, 46
    cajas, relaciones = {}, []
    y_fila, alto_fila = 20, 0
    for i, n in enumerate(nombres):
        m = modelos[n]
        campos = [f for f in m._meta.get_fields() if getattr(f, "concrete", False) and f.name != "id"]
        lineas = []
        for f in campos[:10]:
            if f.is_relation and f.related_model:
                lineas.append(f"{f.name} → {f.related_model.__name__}")
                relaciones.append((n, f.related_model.__name__, f.name))
            else:
                lineas.append(f"{f.name}: {f.get_internal_type().replace('Field', '')}")
        for f in campos[10:]:
            if f.is_relation and f.related_model:
                relaciones.append((n, f.related_model.__name__, f.name))
        if len(campos) > 10:
            lineas.append(f"… y {len(campos) - 10} campos más")
        col = i % columnas
        if col == 0 and i:
            y_fila += alto_fila + sep_y
            alto_fila = 0
        alto = 30 + alto_linea * len(lineas) + 8
        alto_fila = max(alto_fila, alto)
        cajas[n] = {"x": 20 + col * (ancho + sep_x), "y": y_fila, "alto": alto, "lineas": lineas,
                    "titulo": str(m._meta.verbose_name).capitalize()}
    total_alto = y_fila + alto_fila + 20
    total_ancho = 20 + columnas * (ancho + sep_x)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_ancho} {total_alto}" width="100%" '
              f'role="img" aria-label="Diagrama de entidades y relaciones">',
              '<defs><marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
              'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#5B6569"/></marker></defs>']
    vistos = set()
    for origen, destino, campo in relaciones:
        if origen not in cajas or destino not in cajas or (origen, destino) in vistos:
            continue
        vistos.add((origen, destino))
        a, b = cajas[origen], cajas[destino]
        if origen == destino:
            x, y = a["x"] + ancho, a["y"] + 20
            partes.append(f'<path d="M{x} {y} c 30 0 30 30 0 30" fill="none" stroke="#5B6569" marker-end="url(#flecha)"/>')
            continue
        x1, y1 = _borde(a, b, ancho)
        x2, y2 = _borde(b, a, ancho, margen=3)
        partes.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#9AA4A0" '
                      f'stroke-width="1.4" marker-end="url(#flecha)"/>')
    for n, c in cajas.items():
        partes.append(f'<g><rect x="{c["x"]}" y="{c["y"]}" width="{ancho}" height="{c["alto"]}" rx="6" fill="#fff" '
                      f'stroke="#1E5B47" stroke-width="1.5"/>'
                      f'<rect x="{c["x"]}" y="{c["y"]}" width="{ancho}" height="24" rx="6" fill="#1E5B47"/>'
                      f'<text x="{c["x"] + 10}" y="{c["y"] + 16}" fill="#fff" font-size="12.5" font-weight="700">'
                      f'{escape(n)}</text>')
        for j, linea in enumerate(c["lineas"]):
            partes.append(f'<text x="{c["x"] + 10}" y="{c["y"] + 40 + j * alto_linea}" font-size="10.5" fill="#1E2427">'
                          f'{escape(linea)}</text>')
        partes.append("</g>")
    partes.append("</svg>")
    return "".join(partes), relaciones


def _descripcion_modelo(m) -> str:
    """Primera línea del docstring; Django pone «Modelo(campo, …)» cuando no hay, y eso no se muestra."""
    doc = (m.__doc__ or "").strip()
    if not doc or doc.startswith(f"{m.__name__}("):
        return ""
    return doc.splitlines()[0]


def modelo_html() -> str:
    svg, relaciones = modelo_svg()
    filas = "".join(f"<tr><td>{escape(o)}</td><td><code>{escape(c)}</code></td><td>{escape(d)}</td></tr>"
                    for o, d, c in relaciones)
    modelos = "".join(
        f"<tr><td><b>{escape(m.__name__)}</b></td><td>{escape(str(m._meta.verbose_name).capitalize())}</td>"
        f"<td><code>{escape(m._meta.db_table)}</code></td>"
        f"<td class='num'>{sum(1 for f in m._meta.get_fields() if getattr(f, 'concrete', False))}</td>"
        f"<td>{escape(_descripcion_modelo(m))}</td></tr>"
        for m in apps.get_app_config("acervo").get_models())
    contenido = (
        "<p>Modelo de datos de la aplicación <code>acervo</code>: la descripción ISAD(G) multinivel en una tabla "
        "jerárquica, separada de la ubicación física (depósito, estante, cuerpo, entrepaño y caja), como en ICA-AtoM. "
        "Funciona igual en SQLite y en PostgreSQL. El detalle de cada campo está en el diccionario de datos.</p>"
        f"<h2>Diagrama de entidades y relaciones</h2><figure>{svg}</figure>"
        "<p class='nota'>Cada caja muestra hasta diez campos; las flechas van de la tabla que tiene la clave foránea a "
        "la tabla referida. La flecha que vuelve sobre UnidadDescripcion es la jerarquía (unidad superior y fondo).</p>"
        "<h2>Tablas</h2><table><thead><tr><th>Modelo</th><th>Nombre</th><th>Tabla</th><th class='num'>Campos</th>"
        f"<th>Descripción</th></tr></thead><tbody>{modelos}</tbody></table>"
        "<h2>Relaciones</h2><table><thead><tr><th>Desde</th><th>Campo</th><th>Hacia</th></tr></thead>"
        f"<tbody>{filas}</tbody></table>"
    )
    return documentos.html("acervo/evidencias/base.html", f"Modelo de datos de {settings.NOMBRE_PRODUCTO}", contenido=contenido)


def diccionario_xlsx() -> bytes:
    from openpyxl import Workbook

    from ..views import _diccionario
    from .exportador import _estilo_tabla

    wb = Workbook()
    ws = wb.active
    ws.title = "Diccionario"
    ws["A1"] = f"DICCIONARIO DE DATOS · {settings.NOMBRE_PRODUCTO}"
    ws["A2"] = f"Versión {settings.VERSION} · generado {date.today().isoformat()}"
    enc = 4
    cabecera = ["TABLA", "MODELO", "CAMPO", "ETIQUETA", "TIPO", "ADMITE NULO", "OPCIONES", "AYUDA"]
    for i, c in enumerate(cabecera, start=1):
        ws.cell(row=enc, column=i, value=c)
    fila = enc + 1
    for m in _diccionario():
        for c in m["campos"]:
            for i, v in enumerate([m["tabla"], m["nombre"], c["nombre"], c["etiqueta"], c["tipo"],
                                   "Sí" if c["nulo"] else "No", c["opciones"], c["ayuda"]], start=1):
                ws.cell(row=fila, column=i, value=v)
            fila += 1
    _estilo_tabla(ws, enc, len(cabecera), {"A": 28, "B": 24, "C": 26, "D": 36, "E": 22, "F": 10, "G": 40, "H": 60})
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def _ultimo_paquete() -> dict | None:
    carpeta = Path(settings.SGD_EXPORTES_DIR) / "paquetes"
    zips = sorted(carpeta.glob(f"{settings.NOMBRE_PRODUCTO}_*.zip"), key=lambda p: p.stat().st_mtime) if carpeta.exists() else []
    if not zips:
        return None
    return {"nombre": zips[-1].name, "sha256": sha256(zips[-1]), "tamano": zips[-1].stat().st_size}


def entorno() -> list[tuple[str, str]]:
    import django

    from .paquete import commit_git

    return [("Versión del sistema", settings.VERSION), ("Commit", commit_git() or "—"),
            ("Python", platform.python_version()), ("Django", django.get_version()),
            ("SQLite", sqlite3.sqlite_version), ("Sistema operativo", platform.platform())]


def version_html(huella: dict, paquete: dict | None) -> str:
    meta = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in entorno())
    meta += f"<dt>Huella del código fuente</dt><dd class='codigo'>{huella['sha256']} ({huella['archivos']} archivos, sin vendor/)</dd>"
    if paquete:
        meta += (f"<dt>Paquete de instalación</dt><dd class='codigo'>{escape(paquete['nombre'])} · SHA-256 "
                 f"{paquete['sha256']}</dd>")
    cambios = documentos.markdown_a_html((Path(settings.BASE_DIR) / "CHANGELOG.md").read_text(encoding="utf-8"))
    contenido = f"<dl class='meta'>{meta}</dl>{cambios}"
    return documentos.html("acervo/evidencias/base.html", f"Notas de versión · {settings.NOMBRE_PRODUCTO} {settings.VERSION}",
                           contenido=contenido)


def salida_pruebas() -> dict:
    """Ejecuta las pruebas automáticas en un proceso aparte y devuelve su salida."""
    from time import perf_counter

    inicio = perf_counter()
    r = subprocess.run([sys.executable, "manage.py", "test", "acervo", "--noinput"], cwd=settings.BASE_DIR,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600,
                       env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    texto = (r.stdout or "") + (r.stderr or "")
    resumen = next((l for l in texto.splitlines() if l.startswith("Ran ")), "")
    estado = "OK" if r.returncode == 0 else "CON FALLAS"
    return {"texto": texto, "resumen": f"{resumen} · {estado}", "ok": r.returncode == 0,
            "segundos": round(perf_counter() - inicio, 1)}


def salida_verificar() -> str:
    buf = io.StringIO()
    call_command("verificar_sistema", stdout=buf, no_color=True)
    return buf.getvalue()


def registro_html(pruebas: dict | None, verificacion: str) -> str:
    cuerpo = documentos.markdown_a_html((DOCS / "08-registro-de-pruebas.md").read_text(encoding="utf-8"))
    ejecucion = "<h2>Ejecución al generar estas evidencias</h2><dl class='meta'>"
    ejecucion += "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in entorno())
    if pruebas:
        ejecucion += (f"<dt>Pruebas automáticas</dt><dd class='{'ok' if pruebas['ok'] else 'mal'}'>"
                      f"{escape(pruebas['resumen'])} ({pruebas['segundos']} s)</dd>")
    else:
        ejecucion += "<dt>Pruebas automáticas</dt><dd>No se ejecutaron en esta generación (use --con-pruebas).</dd>"
    ejecucion += f"</dl><h3>python manage.py verificar_sistema</h3><pre>{escape(verificacion)}</pre>"
    return documentos.html("acervo/evidencias/base.html", f"Registro de pruebas de {settings.NOMBRE_PRODUCTO}", contenido=ejecucion + cuerpo)


def manual_tecnico_html() -> str:
    partes = []
    for archivo in ("03-arquitectura.md", "05-instalacion.md", "04-marco-normativo.md", "06-hardware-led.md",
                    "07-ia-local.md", "02-analisis-del-acervo.md"):
        texto = (DOCS / archivo).read_text(encoding="utf-8")
        texto = "\n".join(("#" + l) if l.startswith("#") else l for l in texto.splitlines())  # baja un nivel
        partes.append(documentos.markdown_a_html(texto))
    indice = "<ol>" + "".join(f"<li>{escape(a[3:-3].replace('-', ' ').capitalize())}</li>" for a in (
        "03-arquitectura.md", "05-instalacion.md", "04-marco-normativo.md", "06-hardware-led.md", "07-ia-local.md",
        "02-analisis-del-acervo.md")) + "</ol>"
    return documentos.html("acervo/evidencias/base.html", f"Manual técnico de {settings.NOMBRE_PRODUCTO}",
                           contenido=indice + "".join(partes))


def cifras() -> list[tuple[str, str]]:
    from ..models import Caja, EventoAuditoria, Nivel, UnidadDescripcion
    from . import respaldo

    unidades = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    ultimo = EventoAuditoria.objects.filter(accion="respaldo").order_by("-id").first()
    pruebas = respaldo.historial_pruebas(5)
    return [
        ("Unidades descritas", f"{unidades.count():,}".replace(",", ".")),
        ("Cajas ubicadas", str(Caja.objects.count())),
        ("Unidades con datos sensibles", str(unidades.filter(datos_sensibles=True).count())),
        ("Unidades con observaciones de calidad abiertas", str(unidades.exclude(alertas_calidad=[]).count())),
        ("Eventos en la bitácora", str(EventoAuditoria.objects.count())),
        ("Cadena de auditoría", "íntegra" if auditoria.verificar_cadena()["integra"] else "ROTA"),
        ("Último respaldo", ultimo.fecha.strftime("%Y-%m-%d %H:%M") if ultimo else "ninguno"),
        ("Pruebas de restauración", "; ".join(f"{p['fecha']:%Y-%m-%d} ronda {p.get('ronda') or '—'}: "
                                              f"{'correcta' if p.get('ok') else 'con errores'}" for p in pruebas)
         or "ninguna todavía"),
    ]


def anexo_html() -> str:
    tabla = "".join(f"<tr><td>{escape(k)}</td><td>{escape(v)}</td></tr>" for k, v in cifras())
    cuerpo = documentos.markdown_a_html((DOCS / "09-componente-tecnologico-pgd.md").read_text(encoding="utf-8"))
    cuerpo = cuerpo.replace("<h1", "<h2 hidden").replace("</h1>", "</h2>", 1)
    contenido = (f"{cuerpo}<h2>Cifras al generar este anexo</h2><table><tbody>{tabla}</tbody></table>")
    return documentos.html("acervo/evidencias/base.html", "Componente tecnológico del Plan de Gestión Documental",
                           contenido=contenido)


def ficha_dnda_html(huella: dict, cfg: dict | None = None) -> str:
    from .licencias import terceros

    obra = (cfg or cargar()).get("obra", {})

    lenguajes = ", ".join(f"{ext[1:].upper()} ({n} líneas)" for ext, n in sorted(huella["lineas"].items()))
    datos = [
        ("Título de la obra", settings.NOMBRE_PRODUCTO),
        ("Versión", settings.VERSION),
        ("Clase de obra", "Soporte lógico (software): programa de computador, descripción del programa y material auxiliar"),
        ("Autor", obra.get("autor", "")),
        ("Titular de los derechos patrimoniales", obra.get("titular", "")),
        ("Entidad usuaria", "Instituto de Cultura de El Carmen de Viboral"),
        ("País de origen", "Colombia"),
        ("Fecha de creación", "Noviembre de 2026 (versión 1.0.0: 2026-11-08)"),
        ("Lenguajes y formatos", lenguajes),
        ("Plataforma", "Python 3.11 a 3.13, Django 5.2 LTS, SQLite; Windows Server 2012 R2 o superior, Linux y Raspberry Pi"),
        ("Descripción", "Sistema local, sin servicios en la nube, para describir el acervo histórico con ISAD(G) y NTC 4095, "
                        "ubicar cada documento en la estantería (vista de sala y luces opcionales), buscar y consultar con "
                        "control de datos sensibles, generar instrumentos archivísticos (CCD, FUID, TCA, BANTER, EAD) y "
                        "conservar con respaldos verificables y bitácora encadenada."),
        ("Huella del código fuente (SHA-256)", f"{huella['sha256']} · {huella['archivos']} archivos propios"),
        ("Componentes de terceros", ", ".join(f"{t['nombre']} {t['version']} ({t['licencia']})" for t in terceros())),
        ("Licencia de distribución", obra.get("licencia", "")),
    ]
    tabla = "".join(f"<tr><th style='width:30%'>{escape(k)}</th><td>{escape(v)}</td></tr>" for k, v in datos)
    contenido = ("<p>Datos para diligenciar el formulario de registro de soporte lógico de la Dirección Nacional de "
                 "Derecho de Autor (DNDA). Verifíquelos contra el formulario vigente antes de radicar.</p>"
                 f"<table><tbody>{tabla}</tbody></table>")
    return documentos.html("acervo/evidencias/base.html", "Ficha para el registro del software en la DNDA",
                           contenido=contenido)


# ---------------------------------------------------------------------------
# Generación
# ---------------------------------------------------------------------------
def generar(fecha: str | None = None, version: str | None = None, con_pruebas: bool = False, usuario="",
            destino: Path | None = None) -> dict:
    from ..models import Configuracion, Nivel, UnidadDescripcion
    from . import banter, ead, exportador, licencias, respaldo

    cfg = cargar()
    fecha = fecha or date.today().isoformat()
    carpeta = Path(destino) if destino else documentos.carpeta_evidencias(fecha)
    carpeta.mkdir(parents=True, exist_ok=True)
    archivos: list[dict] = []
    por_clave = {e["clave"]: e for e in cfg["evidencias"]}

    def guardar(clave: str, extension: str, contenido) -> Path:
        ruta = carpeta / nombre(cfg, clave, extension, fecha, version)
        if isinstance(contenido, Path):
            shutil.copy2(contenido, ruta)
        elif isinstance(contenido, str):
            ruta.write_text(contenido, encoding="utf-8", newline="")  # mismos bytes (y huella) en cualquier sistema
        else:
            ruta.write_bytes(contenido)
        archivos.append({"clave": clave, "ruta": ruta, **por_clave[clave]})
        return ruta

    licencias.escribir_terceros()
    huella = huella_codigo()
    paquete = _ultimo_paquete()
    guardar("modelo", "html", modelo_html())
    guardar("diccionario", "xlsx", diccionario_xlsx())
    guardar("version", "html", version_html(huella, paquete))
    pruebas = salida_pruebas() if con_pruebas else None
    if pruebas:
        guardar("salida_pruebas", "txt", pruebas["texto"])
    verificacion = salida_verificar()
    guardar("registro_pruebas", "html", registro_html(pruebas, verificacion))
    for clave, archivo in MANUALES_EVIDENCIA:
        guardar(clave, "html", documentos.documento_markdown(DOCS / "manuales" / archivo))
    guardar("manual_tecnico", "html", manual_tecnico_html())
    guardar("ficha_dnda", "html", ficha_dnda_html(huella, cfg))
    guardar("ccd", "xlsx", exportador.ccd_xlsx(None))
    guardar("fuid", "xlsx", exportador.fuid_xlsx(None))
    guardar("banter", "xlsx", banter.xlsx())
    guardar("tca", "xlsx", exportador.tca_xlsx(None))
    guardar("catalogo", "html", exportador.catalogo_html())
    fondo = UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).first()
    if fondo is not None:
        guardar("ead", "xml", ead.generar(fondo, publico=True))
    sistema = Configuracion.actual()
    copia = respaldo.crear_respaldo(sistema, usuario=usuario, conservar=sistema.respaldos_a_conservar)
    verif_respaldo = respaldo.verificar(copia)
    guardar("respaldo", "zip", copia)
    rondas = {}
    for ronda in (1, 2):
        informe = _ultima_prueba(ronda)
        rondas[ronda] = informe
        if informe and Path(informe["informe_html"]).exists():
            guardar(f"prueba_restauracion_{ronda}", "html", Path(informe["informe_html"]))
    guardar("anexo_pgd", "html", anexo_html())

    resumen = {
        "fecha": fecha, "version": settings.VERSION, "huella": huella, "paquete": paquete, "pruebas": pruebas,
        "verificacion": verificacion, "respaldo": {"nombre": copia.name, "ok": verif_respaldo["ok"]}, "rondas": rondas,
    }
    guardar("acta", "html", acta_html(cfg, archivos, resumen))
    indice_csv, indice_html = indice(cfg, archivos)
    guardar("indice", "csv", indice_csv)
    guardar("indice", "html", indice_html)
    auditoria.registrar("evidencias", f"Evidencias PRO-SEG-01 generadas ({len(archivos)} archivos) en {carpeta}",
                        usuario=usuario, datos={"fecha": fecha, "archivos": [a["ruta"].name for a in archivos]})
    return {"carpeta": carpeta, "archivos": archivos, "resumen": resumen}


def _ultima_prueba(ronda: int) -> dict | None:
    carpeta = Path(settings.SGD_EXPORTES_DIR) / "evidencias" / "pruebas_restauracion"
    informes = sorted(carpeta.glob(f"*_ronda-{ronda}.json")) if carpeta.exists() else []
    if not informes:
        return None
    datos = json.loads(informes[-1].read_text(encoding="utf-8"))
    datos["informe_html"] = str(informes[-1].with_suffix(".html"))
    return datos


def acta_html(cfg: dict, archivos: list[dict], r: dict) -> str:
    from django.template.loader import render_to_string

    por_clave = {}
    for a in archivos:
        por_clave.setdefault(a["clave"], []).append({"nombre": a["ruta"].name, "sha256": sha256(a["ruta"])})
    entregables = []
    for actividad, titulo, claves in ENTREGABLES:
        evid = [e for c in claves for e in por_clave.get(c, [])]
        faltan = [c for c in claves if c not in por_clave and c != "salida_pruebas"]
        estado = "Entregado" if not faltan else ("Parcial" if evid else "Pendiente")
        if actividad == "16.1":
            estado += " · el PGD lo formula y aprueba el ICPA; el sistema entrega su componente tecnológico"
        if actividad == "7.1" and faltan:
            estado = "Parcial · falta la ronda " + ", ".join(c[-1] for c in faltan if c.startswith("prueba"))
        entregables.append({"actividad": actividad, "titulo": titulo, "evidencias": evid, "estado": estado})
    from .respaldo import RONDAS

    rondas = [{"titulo": f"Restauración, {texto[0].lower()}{texto[1:]}", "informe": r["rondas"].get(n),
               "fecha": (r["rondas"].get(n) or {}).get("fecha_prueba", "").replace("T", " ")}
              for n, texto in RONDAS.items()]
    contexto = documentos.contexto_base(f"Acta de entrega de {settings.NOMBRE_PRODUCTO}", cfg=cfg, entregables=entregables, r=r,
                                        rondas=rondas, pendientes=PENDIENTES_EN_SITIO)
    return render_to_string("acervo/evidencias/acta.html", contexto)


def indice(cfg: dict, archivos: list[dict]) -> tuple[str, str]:
    filas = [{"archivo": a["ruta"].name, "actividad": a["actividad"], "tipo": a["tipo"], "descripcion": a["descripcion"],
              "tamano": a["ruta"].stat().st_size, "sha256": sha256(a["ruta"])} for a in archivos]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["archivo", "actividad", "tipo", "descripcion", "tamano", "sha256"])
    w.writeheader()
    w.writerows(filas)
    tabla = "".join(f"<tr><td class='codigo'>{escape(f['archivo'])}</td><td>{escape(f['actividad'])}</td>"
                    f"<td>{escape(f['tipo'])}</td><td class='num'>{f['tamano']:,}</td><td class='codigo'>{f['sha256']}</td></tr>"
                    for f in filas)
    contenido = (f"<p>Evidencias del protocolo PRO-SEG-01. Responsable: {escape(cfg['responsable']['nombre'])} "
                 f"({escape(cfg['responsable']['rol'])}). Cada archivo se puede comprobar recalculando su huella "
                 "SHA-256 (en Windows: <code>certutil -hashfile ARCHIVO SHA256</code>).</p>"
                 "<table><thead><tr><th>Archivo</th><th>Actividad</th><th>Tipo</th><th class='num'>Bytes</th>"
                 f"<th>SHA-256</th></tr></thead><tbody>{tabla}</tbody></table>")
    return ("﻿" + buf.getvalue(),
            documentos.html("acervo/evidencias/base.html", "Índice de evidencias PRO-SEG-01", contenido=contenido))
