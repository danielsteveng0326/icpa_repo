# Cesión de los derechos patrimoniales de autor sobre el SGD Acervo

> **Borrador para revisión jurídica.** Este documento no tiene efecto hasta que lo firmen las dos partes. Antes de firmarlo, la oficina jurídica del Instituto debe revisarlo y verificar las normas citadas contra el texto vigente. Los datos entre corchetes se completan al firmar.

## 1. Partes

- **Cedente y autor:** James Mosquera Rentería, identificado con [tipo y número de documento], creador del software.
- **Cesionario:** Instituto de Cultura de El Carmen de Viboral, [NIT], representado por [nombre y cargo del representante legal o su delegado].

## 2. Objeto

El cedente transfiere al Instituto la totalidad de los derechos patrimoniales de autor sobre el software **«SGD Acervo · Sistema de gestión del acervo histórico»**.

La cesión cubre:

- la versión que conste en el acta de entrega;
- su código fuente y su código objeto;
- la documentación, los manuales, los scripts de instalación, las plantillas y los archivos de configuración;
- las versiones anteriores y las obras derivadas que el cedente haya hecho para el Proyecto Archivo 2026.

La obra se identifica con la huella SHA-256 del código fuente que figura en la ficha para el registro en la DNDA y en el acta de entrega. Esos documentos los genera el sistema con `python manage.py generar_evidencias`, tipos FIC y ACTA.

## 3. Derechos que se ceden

La cesión es **total, exclusiva, sin límite de territorio y por todo el tiempo de protección** que reconoce la ley. Comprende los derechos de:

1. **Reproducción:** por cualquier medio y en cualquier formato.
2. **Transformación:** adaptación, traducción, modificación, corrección y creación de obras derivadas.
3. **Distribución:** copias, por cualquier título, incluida la licencia a terceros, con o sin código abierto.
4. **Comunicación pública y puesta a disposición**, incluida la consulta en red.

Normas de referencia, para verificar contra el texto vigente:

- la Decisión Andina 351 de 1993: los programas de ordenador se protegen como obras literarias (art. 23) y su art. 13 regula los derechos patrimoniales;
- la Ley 23 de 1982 y la Ley 1915 de 2018.

Con la cesión, el Instituto queda como único titular de los derechos patrimoniales. Como titular, decide:

- si el software es solo para su uso;
- si lo licencia a otras entidades;
- si lo publica como software libre. Si elige esto último, el texto de la licencia AGPL-3.0 está en `AGPL-3.0.txt`.

## 4. Derechos morales

Los derechos morales son del autor y no se ceden ni se renuncian (Ley 23 de 1982, art. 30). El Instituto mantiene la mención **«Autor: James Mosquera Rentería»** en la documentación y en los registros. También respeta la integridad de la obra en los términos de la ley.

## 5. Componentes de terceros

El software incluye componentes de terceros que **no son objeto de esta cesión**. Están listados en `TERCEROS.md`:

- paquetes de Python en `vendor/`, con licencias BSD, MIT, Apache 2.0 y ZPL 2.1;
- las fuentes Bitter y Atkinson Hyperlegible, con licencia SIL OFL 1.1.

Cada componente conserva su propia licencia, y el Instituto los usa conforme a ella. Todas esas licencias permiten el uso institucional y la redistribución.

## 6. Datos del acervo

Los datos del acervo son del Instituto, al margen de esta cesión:

- las descripciones;
- las imágenes;
- los respaldos;
- la bitácora.

El software los exporta en formatos abiertos: Excel, CSV, JSON `sgd-acervo/1`, EAD 2002 y HTML.

## 7. Entrega

El cedente entrega al Instituto lo siguiente:

- el paquete de instalación, con sus huellas SHA-256 (`SHA256SUMS.txt`);
- el código fuente completo;
- la documentación;
- las evidencias del protocolo PRO-SEG-01.

El acta de entrega relaciona cada pieza con su huella.

## 8. Contraprestación

[La que establezca el contrato del Proyecto Archivo 2026, o la que acuerden las partes.]

## 9. Forma y registro

La transferencia de derechos patrimoniales debe constar por escrito (Ley 23 de 1982, art. 183, modificado por la Ley 1450 de 2011, art. 30).

Para que sea oponible a terceros, la cesión se inscribe en el Registro Nacional del Derecho de Autor de la Dirección Nacional de Derecho de Autor (DNDA). El Instituto también registra el software con los datos de la ficha que genera el sistema (tipo FIC).

---

Firmas:

| Cedente y autor | Cesionario |
|---|---|
| James Mosquera Rentería | Instituto de Cultura de El Carmen de Viboral |
| [documento] | [nombre y cargo] |
| Fecha: ____________ | Fecha: ____________ |
