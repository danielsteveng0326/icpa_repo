# SGD Acervo · guía para trabajar en este repositorio

Sistema de gestión del acervo histórico del Instituto de Cultura de El Carmen de Viboral (Proyecto Archivo 2026). Autor: James Mosquera Rentería, que cede los derechos patrimoniales al Instituto (borrador en `licencias/`).

**Requisitos vigentes:** `propuestas/Requisitos_SGD_Acervo_v2.md`. Léelo antes de cambiar el modelo de datos, el buscador o la ficha. Las decisiones del equipo de archivo están ahí (P01 a P33); no las cambies por criterio técnico. Si algo choca con una norma o con el cronograma, avísalo y deja que decida Daniel.

## Reglas que no se negocian

- **Solo local.** Nada depende de internet ni de la nube: ni CDN, ni fuentes remotas, ni APIs externas, ni telemetría. Las dependencias Python van vendorizadas en `vendor/` (puras, sin compilar) y el sistema arranca sin `pip`.
- **Funciona completo con los módulos de luz e IA apagados.** Esos módulos se cargan solo si están activos en Configuración.
- **La tira LED en la estantería es un requisito futuro firme.** Todo cambio en el modelo de ubicación (estante, cuerpo, entrepaño, caja) conserva el mapa de LED: LED inicial, LED por caja y excepción por caja. La vista de sala y la tira comparten el mismo estado. Ver la sección 4.3 de los requisitos.
- **Nada se corrige en silencio.** Todo dato normalizado conserva su valor original y su procedencia (archivo, hoja, fila). Lo que no encaja en una regla va a la tabla de calidad.
- **La IA solo propone.** Devuelve JSON (palabras clave, años, fondo, acción) y la base de datos responde. Lo generado queda como borrador hasta que una persona lo valida.
- **Sin marcas ajenas.** El producto se llama «SGD Acervo» y el JSON completo es `sgd-acervo/1`. No se menciona ninguna otra plataforma o marca de producto en ningún lado: ni en el código, ni en la interfaz, ni en los exportes, ni en la documentación. El autor que figura es James Mosquera Rentería (decisión de Daniel, 2026-11-26).
- **Ninguna credencial** en el código, en el repositorio, en los datos de prueba ni en la documentación.
- **Bitácora:** cada cambio de datos registra un evento de auditoría encadenado (`acervo/services/auditoria.py`). No hay borrados sin dejar rastro.
- Interfaz, mensajes, nombres de modelos y comentarios en español. Fechas AAAA-MM-DD.

## Stack y entorno

- Python 3.11 a 3.13 (mantener compatibilidad con 3.11), Django 5.2 LTS, SQLite en modo WAL, waitress, WhiteNoise. Plantillas Django, CSS propio y JS mínimo, sin frameworks de frontend ni pasos de compilación.
- Destino principal: HP ProLiant ML110 Gen9 con Windows Server 2012 R2 y 8 GB de RAM, más Linux o Raspberry Pi. Evitar lo que no corra ahí: procesos pesados, servicios aparte, dependencias con binarios.
- La app `acervo` debe poder migrar a PostgreSQL sin cambios: nada de SQL específico de SQLite. La búsqueda usa un campo normalizado (minúsculas, sin tildes) y ordena por relevancia en Python; funciona igual en los dos motores.

## Comandos

```
python servidor.py                       # servidor en http://127.0.0.1:8000
python manage.py test acervo             # pruebas (deben pasar todas antes de cerrar un cambio)
python manage.py verificar_sistema       # integridad de base, auditoría, mapa de LED y códigos únicos
python manage.py aplicar_plano           # recalcula ubicaciones con la estantería de la base (la verificación en sitio se hace en el sistema)
python manage.py generar_plantilla       # regenera datos/plantilla_carga.xlsx (plantilla única, P33)
python manage.py makemigrations acervo   # toda migración nueva debe conservar los datos existentes
python manage.py prueba_restauracion --ronda 1|2   # restaura un respaldo aparte, sin tocar los datos, y deja el informe
python manage.py preparar_instalacion     # migraciones, corte del equipo (datos/corte.json) y diagnóstico del equipo
python manage.py empaquetar --python <embeddable.zip> --navegador <Firefox ESR 115.exe>   # paquete para la USB con INSTALAR.bat
python manage.py generar_evidencias --con-pruebas  # evidencias PRO-SEG-01, acta e índice (nombres en datos/evidencias.json)
```

## Mapa del código

- `nucleo/`: configuración de Django; `VERSION` en `settings.py`.
- `acervo/models.py`: Configuracion, Deposito, Estante (el tramo), Cuerpo (el módulo, con el mapa de LED), Caja (con subsección y ubicación de la matriz), UnidadDescripcion (todos los niveles ISAD(G) en una tabla jerárquica, con `tipo_documental` y `origen_sensible`), PuntoAcceso (índices de personas, lugares y temas), ObjetoDigital, Consulta, Termino (árbol del BANTER con el acceso de la TCA), Instrumento y VersionInstrumento, LoteImportacion, EventoAuditoria.
- `acervo/permisos.py`: roles del 2026-12-13: desarrollador (superusuario, modo desarrollador), administrador (grupo «Administrador», el archivista: todo menos lo técnico), descriptor (grupo «Descriptor») y consulta libre. Decoradores `requiere_desarrollador`, `requiere_admin` y `requiere_descriptor`.
- `acervo/views.py` (ficha, estantería, gestión, usuarios, institución, manual por rol, fotografías), `acervo/vistas_busqueda.py` (buscador, índices, mi lista) y `acervo/vistas_instrumentos.py` (BANTER, instrumentos archivísticos, listas controladas, rótulos).
- `acervo/services/`: importador (matrices Excel y plantilla única), instructivos (lector de los .docx del equipo), ccd (serie y subserie del BANTER por título, reclasificación), tca (TCA del equipo y versión pública), instrumentos (alta con documento, una carpeta por instrumento en `instancia/media/instrumentos/<código>/`, versiones y anulación, «actualizar el sistema desde esta versión» y, en modo desarrollador, inclusión en el paquete: `datos/instrumentos/catalogo.json`), corte (corte del equipo de una instalación nueva), fotografias (pantalla de ingreso), diagnostico (diagnóstico del equipo), reglas_datos (fechas, folios R/V, personas, lugares, temas y columnas de búsqueda), codigos (código de referencia con subsección y consecutivo), plano (estante › cuerpo › entrepaño; la base es la fuente y `plano_deposito.json` solo siembra una instalación vacía), verificacion (verificación en sitio desde el sistema), sensibles (sugerencia y marca), plantilla (plantilla única de carga), normalizar, busqueda (consulta en la URL, filas Y/O/NO, facetas), exportador (FUID, CCD, TCA, CSV AtoM, catálogo HTML, JSON), ead (EAD 2002), banter, rotulos (QR con segno), respaldo (con la prueba de restauración), auditoria, led (animación en pantalla y LED opcional), intencion e ia (intérprete por reglas y modelo local opcional), estadisticas, paquete (instalación sin internet), recuperacion (restablecer la clave del administrador desde el propio servidor con un código en su disco), evidencias y documentos (PRO-SEG-01, acta, anexo del PGD; HTML autocontenido), licencias (terceros de `vendor/`).
- `licencias/`: borrador de la cesión de derechos patrimoniales al Instituto, texto de la AGPL-3.0 (por si el Instituto decide publicarlo) y `TERCEROS.md`, que genera `generar_evidencias`.
- `acervo/templates/acervo/`: vistas; `_muro.html` es la vista de sala (un módulo por cuerpo).
- `datos/`: corte del equipo (`corte.json`: matriz del Fondo Alcaldía del 2026-11-30, `instrumentos/` con el BANTER INS.03 y la TCA INS.05 en .docx y su `catalogo.json`, `fotografias/`), plantilla de carga, estructura del CCD (`estructura.json`), plano del depósito, reglas de clasificación (apuntan a las categorías del BANTER del equipo) y de datos sensibles, nombres de las evidencias (`evidencias.json`; titular del protocolo: James Mosquera Rentería, JM).
- `docs/`: manuales por rol en `docs/manuales/` (MAN-01 consulta libre, MAN-02 descriptor, MAN-03 administrador, MAN-04 desarrollador; estructura ejecutiva, botón *Manual* con anclas `{#seccion}` que usa `context_processors.ANCLAS_MANUAL`), análisis, arquitectura, marco normativo, instalación, LED, IA y registro de pruebas. Se muestran dentro del sistema; actualízalos con cada cambio visible.
- `INSTALAR.bat` (raíz) y `scripts/reiniciar_servidor.bat`: instalación desde la memoria USB y reinicio. Los .bat van en ASCII con CRLF (cmd de Windows Server 2012 R2).

## Cómo cerrar un cambio

1. Las pruebas pasan; si el cambio es nuevo, tiene su prueba en `acervo/tests/`.
2. `docs/08-registro-de-pruebas.md` y el documento de `docs/` afectado quedan actualizados.
3. Si cambia el modelo, la migración conserva los datos y el valor original de lo transformado.
4. Si cambia algo que el equipo de archivo decidió, se cita la pregunta (P01 a P33) o la decisión que lo respalda.
