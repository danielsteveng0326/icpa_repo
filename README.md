# SGD Acervo · Edición Slim Offline

Sistema de gestión documental del acervo histórico del Instituto de Cultura de El Carmen de Viboral. Funciona 100 % sin internet, en el servidor del Centro de Historia (Windows Server 2012 R2) o en una Raspberry Pi, y es el piloto del módulo de gestión documental de CiviData.

Versión 2.0.0-rc1, candidata a la entrega. Incluye:

- la estructura de datos decidida por el equipo de archivo el 24 de noviembre de 2026 (Bloque A);
- el buscador, la ficha, los instrumentos y los rótulos (Bloque B);
- el cierre y la entrega (Bloque C): prueba de restauración, paquete de instalación, evidencias PRO-SEG-01, acta y anexo del PGD.

Requisitos en `propuestas/Requisitos_SGD_Acervo_v2.md`; cambios por versión en `CHANGELOG.md`.

- Descripción multinivel ISAD(G) / NTC 4095: un solo fondo, Alcaldía, con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería, provisionales. Las series se proponen por nombre, sin código. El Fondo Alcaldía ya está cargado (1.667 unidades, 26 cajas).
- Código de referencia único por unidad: `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001` (subsección, caja, legajo y consecutivo). El código anterior se conserva.
- Ubicación con signatura ES-CU-EN (estante, cuerpo y entrepaño), plano del depósito y hoja de verificación en sitio.
- Reglas de datos del equipo: fechas AAAA-MM-DD y parciales, fecha deducida entre corchetes, folios recto y vuelto, personas una por línea, lugares como rutas. Todo valor normalizado guarda el original.
- Datos sensibles: el archivista marca cada caso y la consulta pública lo describe sin nombres.
- Buscador: búsqueda rápida en lenguaje natural (intérprete por reglas y, opcionalmente, un modelo local), avanzada por campos con Y/O/NO, por número, facetas que se suman, índices de personas, lugares y temas, y «mi lista» para preparar la consulta en sala.
- Ficha ISAD(G) con impresión limpia, exportación EAD 2002 y CSV, enlace permanente e índices como enlaces.
- Vista de sala animada, una por cuerpo, y navegación lumínica opcional: 13 LED por caja, brillo máximo del 20 %, el mismo estado en pantalla y en la tira.
- FUID por subsección, CCD por nombres, TCA, BANTER, EAD del fondo, CSV para ICA-AtoM, catálogo HTML sin servidor, JSON `cividata-acervo/1` y plantilla única de carga para Juzgado y Tesorería.
- Rótulos de caja media carta con QR que abre la caja en la red local; listas controladas editables.
- Calidad de datos sin correcciones silenciosas, auditoría encadenada con SHA-256 y respaldos verificables, con prueba de restauración que no toca los datos en uso.
- Paquete de instalación sin internet con huellas SHA-256, evidencias PRO-SEG-01 con nombre normalizado, acta de entrega y componente tecnológico del PGD.
- Un administrador, una cuenta de descriptor por persona del equipo y consulta pública de solo lectura en la red local.

## Arranque rápido

**Windows:** descomprima el paquete `SGD-Acervo_<versión>_<fecha>.zip` en `D:\SGD-Acervo`, compruébelo con `python\python.exe scripts\verificar_paquete.py` y ejecute `iniciar.bat`. Si el paquete no trae Python, descomprima Python 3.12 o 3.13 *embeddable* (64 bits) en `D:\SGD-Acervo\python` y ejecute antes `scripts\preparar_python_portable.bat`.

**Raspberry Pi / Linux:** `python3 servidor.py` (Python 3.11 a 3.13).

Abra `http://127.0.0.1:8000`. La primera vez, el asistente crea la cuenta de administrador y carga la matriz del Fondo Alcaldía.

## Documentación

Toda la documentación está en `docs/` y dentro del propio sistema (menú *Documentación*):

1. Manual de uso
2. Análisis del acervo
3. Arquitectura
4. Marco normativo
5. Instalación y operación (incluye el paso de la versión 1.1 a la 2)
6. Navegación lumínica: vista de sala y luces (opcional)
7. IA local
8. Registro de pruebas
9. Componente tecnológico del Plan de Gestión Documental

## Verificación

```
python manage.py test acervo                     # pruebas automáticas
python manage.py verificar_sistema               # base, auditoría, mapa de LED, brillo y códigos únicos
python manage.py aplicar_plano                   # ajusta estantes, cuerpos y cajas a datos/plano_deposito.json
python manage.py generar_plantilla               # regenera datos/plantilla_carga.xlsx
```

## Entrega

```
python manage.py prueba_restauracion --ronda 1   # restaura un respaldo aparte y deja el informe (ronda 2 al cierre)
python manage.py empaquetar --python <embeddable.zip>   # paquete de instalación sin internet
python manage.py generar_evidencias --con-pruebas      # evidencias PRO-SEG-01, acta e índice con huellas
```

Los nombres de las evidencias, las iniciales del responsable (JM, James Mosquera) y los firmantes del acta están en `datos/evidencias.json`.

## Titularidad y licencia

Desarrollo de Daniel Steven González Londoño (TERRIGOV S.A.S.) para el proyecto del acervo histórico 2026.

**La licencia está pendiente** del pacto escrito de titularidad. En `licencias/` hay dos borradores:

- escenario A: uso institucional, para revisión jurídica;
- escenario B: AGPL-3.0, con el texto oficial.

También está la lista de componentes de terceros (`TERCEROS.md`). La ficha para el registro en la DNDA se genera con las evidencias. Los datos del acervo pertenecen al Instituto de Cultura de El Carmen de Viboral. Las fuentes tipográficas Bitter y Atkinson Hyperlegible se distribuyen bajo la licencia SIL Open Font License (ver `acervo/static/acervo/fonts/`). Las dependencias en `vendor/` conservan sus licencias originales (BSD, ZPL, MIT, Apache); entre ellas, segno 1.6.6 (BSD-3, © Lars Heuer) para los códigos QR.
