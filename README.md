# SGD Acervo

Sistema de gestión documental del acervo histórico de la Alcaldía de El Carmen de Viboral. Funciona 100 % sin internet, en el servidor del Centro de Historia (Windows Server 2012 R2) o en una Raspberry Pi.

Versión 2.1.0 (2026-12-15). Incluye la consulta pública del BANTER, equivalencias de índices, seguimiento ambiental, originales por versión e incorporación de Excel con revisión y respaldo. Los originales que faltan se registran desde Instrumentos archivísticos. La migración conserva el corte y el BANTER instalados.

## Funciones de las versiones anteriores

- la estructura de datos decidida por el equipo de archivo el 24 de noviembre de 2026 (Bloque A);
- el buscador, la ficha, los instrumentos y los rótulos (Bloque B);
- el cierre y la entrega (Bloque C): prueba de restauración, paquete de instalación, evidencias PRO-SEG-01, acta y anexo del PGD;
- el corte de avance del equipo del 2026-11-30 con su BANTER (INS.03) y su TCA (INS.05), los cuatro roles con su manual, el registro de instrumentos archivísticos y la instalación desde la memoria USB.

Requisitos en `propuestas/Requisitos_SGD_Acervo_v2.md`; cambios por versión en `CHANGELOG.md`.

- Descripción multinivel ISAD(G) / NTC 4095: un solo fondo, Alcaldía, con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería, provisionales. Las series y subseries son las del BANTER del equipo (INS.03), por nombre y sin código. El corte del equipo del 2026-11-30 viene cargado: 1.839 unidades en Misceláneo, 189 en Judicial y 3 en Tesorería.
- Código de referencia único por unidad: `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001` (subsección, caja, legajo y consecutivo). El código anterior se conserva.
- Ubicación con signatura ES-CU-EN (estante, cuerpo y entrepaño), tomada de la columna UBICACIÓN del equipo, y recorrido digital desde el sistema, sin editar archivos.
- Reglas de datos del equipo: fechas AAAA-MM-DD y parciales, fecha deducida entre corchetes, folios recto y vuelto, personas una por línea, lugares como rutas. Todo valor normalizado guarda el original.
- Datos sensibles y TCA del equipo (INS.05): lo que el archivista marca y lo que la TCA clasifica se publica en versión pública, sin nombres; la consulta completa es en sala.
- Instrumentos archivísticos: cada uno con su documento y sus versiones en su propia carpeta (`instancia/media/instrumentos/<código>/`), derogación, archivo y anulación de versiones; el BANTER y la TCA se actualizan desde su documento.
- Buscador: búsqueda rápida en lenguaje natural (intérprete por reglas y, opcionalmente, un modelo local), avanzada por campos con Y/O/NO, por número, facetas que se suman, índices de personas, lugares y temas, y «mi lista» para preparar la consulta en sala.
- Ficha ISAD(G) con impresión limpia, exportación EAD 2002 y CSV, enlace permanente e índices como enlaces.
- Vista de sala animada, una por cuerpo, y navegación lumínica opcional: 13 LED por caja, brillo máximo del 20 %, el mismo estado en pantalla y en la tira.
- FUID por subsección, CCD por nombres, TCA, BANTER, EAD del fondo, CSV para ICA-AtoM, catálogo HTML sin servidor, JSON `sgd-acervo/1` y plantilla única de carga para Juzgado y Tesorería.
- Rótulos de caja media carta con QR que abre la caja en la red local; listas controladas editables.
- Calidad de datos sin correcciones silenciosas, auditoría encadenada con SHA-256 y respaldos verificables, con prueba de restauración que no toca los datos en uso.
- Paquete de instalación sin internet con huellas SHA-256, evidencias PRO-SEG-01 con nombre normalizado, acta de entrega y componente tecnológico del PGD.
- Cuatro roles: desarrollador (modo desarrollador), administrador (el archivista), descriptor y consulta libre, cada uno con su manual a un clic.
- Bienvenida al abrir el sistema: qué contiene, qué se puede hacer, ingreso del equipo y *Entrar como invitado*. La fotografía (`instancia/fotografias/`) acompaña el ingreso; en el buscador del inicio, la vista de sala va justo debajo.
- Del Excel al sistema: registrar documentos desde la caja o seguidos (*Guardar y registrar otro*), mover varios de caja o de legajo con su código nuevo, renumerar cajas y reemplazar una matriz sin perder lo hecho en el sistema. Las preguntas frecuentes de MAN-02 y MAN-03 lo explican paso a paso.

## Arranque rápido

**Windows (memoria USB):** descomprima el paquete `SGD-Acervo_<versión>_<fecha>.zip` en la memoria, haga clic derecho en `INSTALAR.bat` y elija *Ejecutar como administrador*. Copia el sistema a `D:\SGD-Acervo`, comprueba las huellas, carga el corte del equipo, escribe el diagnóstico, instala Firefox ESR si hace falta, registra el arranque con Windows y abre el sistema.

**Raspberry Pi / Linux:** `python3 manage.py preparar_instalacion && python3 servidor.py` (Python 3.11 a 3.13).

Abra `http://127.0.0.1:8000`. La primera vez, el asistente crea la cuenta del desarrollador; después, en *Usuarios*, se crea la del administrador (archivista).

## Documentación

Toda la documentación está en `docs/` y dentro del propio sistema (menú *Documentación*):

- Manuales por rol en `docs/manuales/` (botón *Manual*): MAN-01 consulta libre, MAN-02 descriptor, MAN-03 administrador y MAN-04 desarrollador.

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
python manage.py verificar_sistema               # base, auditoría, mapa de LED, brillo, códigos y versión pública
python manage.py aplicar_plano                   # recalcula las ubicaciones con la estantería del sistema
python manage.py generar_plantilla               # regenera datos/plantilla_carga.xlsx
```

## Entrega

```
python manage.py prueba_restauracion --ronda 1   # restaura un respaldo aparte y deja el informe (ronda 2 al cierre)
python manage.py preparar_instalacion            # migraciones, corte del equipo y diagnóstico del equipo
python manage.py empaquetar --python <embeddable.zip> --navegador <Firefox Setup 115.x esr.exe>   # paquete para la USB
python manage.py generar_evidencias --con-pruebas      # evidencias PRO-SEG-01, acta e índice con huellas
```

Los nombres de las evidencias, las iniciales del responsable (JM, James Mosquera Rentería) y los firmantes del acta están en `datos/evidencias.json`.

## Titularidad y licencia

**Autor:** James Mosquera Rentería, para el Proyecto Archivo 2026 del Instituto de Cultura de El Carmen de Viboral.

**Titular:** el autor cede al Instituto la totalidad de los derechos patrimoniales. El borrador de la cesión, para revisión jurídica, está en `licencias/CESION-DE-DERECHOS_borrador.md`. Los derechos morales siguen siendo del autor. Una vez firmada, el Instituto decide como titular si el software es solo para su uso o si lo publica; para publicarlo como software libre está el texto de la AGPL-3.0 en `licencias/AGPL-3.0.txt`.

La cesión se inscribe ante la DNDA. La ficha para el registro del software se genera con las evidencias (tipo FIC). En `licencias/TERCEROS.md` están los componentes de terceros, que no se ceden y conservan su licencia. Los datos del acervo pertenecen al Instituto de Cultura de El Carmen de Viboral. Las fuentes tipográficas Bitter y Atkinson Hyperlegible se distribuyen bajo la licencia SIL Open Font License (ver `acervo/static/acervo/fonts/`). Las dependencias en `vendor/` conservan sus licencias originales (BSD, ZPL, MIT, Apache); entre ellas, segno 1.6.6 (BSD-3, © Lars Heuer) para los códigos QR.
