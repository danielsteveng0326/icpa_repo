# SGD Acervo · Edición Slim Offline

Sistema de gestión documental del acervo histórico del Instituto de Cultura de El Carmen de Viboral. Funciona 100 % sin internet, en el servidor del Centro de Historia (Windows Server 2012 R2) o en una Raspberry Pi, y es el piloto del módulo de gestión documental de CiviData.

- Descripción multinivel ISAD(G) / NTC 4095, con el Fondo Alcaldía ya cargado (1.667 unidades, 26 cajas).
- Búsqueda en lenguaje natural con intérprete por reglas y, opcionalmente, un modelo de lenguaje local.
- Mapa de la estantería y navegación lumínica: las cajas encontradas se encienden en el estante.
- Cuadro de clasificación propuesto y validable, FUID, CCD, CSV para ICA-AtoM, catálogo HTML sin servidor.
- Calidad de datos sin correcciones silenciosas, auditoría encadenada con SHA-256, respaldos verificables.
- Apariencia configurable: logo, colores, fondo, tema claro u oscuro.
- Un único administrador; consulta pública de solo lectura en la red local.

## Arranque rápido

**Windows:** copie la carpeta a `D:\SGD-Acervo`, descomprima Python 3.12 o 3.13 *embeddable* (64 bits) en `D:\SGD-Acervo\python`, ejecute `scripts\preparar_python_portable.bat` y luego `iniciar.bat`.

**Raspberry Pi / Linux:** `python3 servidor.py`

Abra `http://127.0.0.1:8000`. La primera vez, el asistente crea la cuenta de administrador y carga la matriz del Fondo Alcaldía.

## Documentación

Toda la documentación está en `docs/` y dentro del propio sistema (menú *Documentación*):

1. Manual de uso
2. Análisis del acervo
3. Arquitectura
4. Marco normativo
5. Instalación y operación
6. Navegación lumínica: vista de sala y luces (opcional)
7. IA local
8. Registro de pruebas

## Verificación

```
python manage.py test acervo           # 39 pruebas automáticas
python manage.py verificar_sistema     # integridad de base, auditoría y mapa de LED
python manage.py aplicar_plano         # ajusta los estantes al plano de la sala (datos/plano_deposito.json)
```

## Titularidad

Desarrollo de Daniel Steven González Londoño (TERRIGOV S.A.S.) para el proyecto del acervo histórico 2026. Las condiciones de licencia y uso se definen en el documento contractual del proyecto. Los datos del acervo pertenecen al Instituto de Cultura de El Carmen de Viboral. Las fuentes tipográficas Bitter y Atkinson Hyperlegible se distribuyen bajo la licencia SIL Open Font License (ver `acervo/static/acervo/fonts/`). Las dependencias en `vendor/` conservan sus licencias originales (BSD, ZPL, MIT, Apache).
