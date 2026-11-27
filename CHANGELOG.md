# Cambios del SGD Acervo

Fechas en AAAA-MM-DD. Las decisiones del equipo de archivo se citan con su pregunta (P01 a P33) o con la decisión de la sección 8 de los requisitos v2.

## Sin publicar

- **Verificación en sitio desde el sistema:** *Estantería → Verificación en sitio* permite:
  - elegir en cada lugar la caja que se encontró;
  - marcar los cuerpos revisados;
  - ajustar el número del estante, cómo lo nombra la matriz vieja y el lado del cuerpo 1.

  Las cajas verificadas ya no se mueven al reimportar, y las no encontradas quedan «sin ubicar». La estantería vive en la base; `datos/plano_deposito.json` solo siembra una instalación vacía. La migración 0007 conserva los datos.
- **Matriz del equipo del 2026-11-23:**
  - columnas UBICACIÓN (tiene prioridad), CARPETA (campo nuevo, no pisa el legajo), CENTRO COSTOS y FONDO;
  - cada fila va a su subsección: el Juzgado, a Judicial (decisión 8.7);
  - personas y temas separados por «/» fuera de paréntesis;
  - las cajas sin UBICACIÓN se ponen junto a otra de su subsección, para verificar.

  Se cargó: 1.819 unidades en Misceláneo y 117 en Judicial.
- **La pared de la sala es el ES1** (antes ES2), como escribe el equipo. Los códigos viejos («ESTANTE 2») se leen como el mismo estante.
- Autoría y titularidad: el autor es James Mosquera Rentería, que cede al Instituto los derechos patrimoniales (borrador de cesión en `licencias/`; reemplaza los escenarios A y B). Se retiran las menciones a marcas y plataformas ajenas: el producto se llama SGD Acervo y el JSON completo usa el formato `sgd-acervo/1`.
- Tema claro y oscuro ordenado: colores de texto legibles en el oscuro, barra lateral más sobria, selector Auto, Claro u Oscuro por navegador, impresión siempre en claro y catálogo HTML con tema oscuro.
- Restablecer la contraseña del administrador sin consola: enlace *¿Olvidó la contraseña?* en el ingreso. Funciona solo desde el propio servidor y con un código de un solo uso que el sistema escribe en `instancia/RECUPERAR_CLAVE.txt`. Vence a los 15 minutos, se anula tras 5 intentos y queda en la bitácora.

## 2.0.0-rc1 · 2026-11-25 · cierre y entrega (Bloque C)

- Prueba formal de restauración sin tocar los datos en uso, con informe y dos rondas: durante la ejecución y al cierre (RNF-04, RF-11, 7.1).
- Paquete de instalación sin internet, con Python portable opcional, `SHA256SUMS.txt` y `scripts/verificar_paquete.py` (RNF-03).
- Evidencias PRO-SEG-01 con nombres configurables en `datos/evidencias.json`: modelo, diccionario, versión, registro de pruebas, manuales, respaldo, instrumentos, anexo del PGD, ficha para la DNDA, acta de entrega e índice con huellas (RNF-06).
- Componente tecnológico del Plan de Gestión Documental (16.1).
- Lista de componentes de terceros y borradores de licencia (luego reemplazados por la cesión de derechos al Instituto).

## 2.0.0-b1 · 2026-11-25 · buscador, ficha e instrumentos (Bloque B)

- Buscador: rápido con ámbito, avanzado con filas Y/O/NO por campo, por número; resultados paginados, facetas acumulables, buscar dentro; toda la consulta en la URL (B-01 a B-05).
- Índices de personas (P26), lugares en árbol (P27) y temas; «mi lista» con CSV e impresión (B-06 a B-08).
- Ficha nueva con impresión, EAD 2002, CSV, enlace permanente, índices como enlaces, lengua y escritura y visor de objetos digitales (F-01 a F-08).
- FUID por subsección (5.1), CCD con firmas (5.6), TCA (5.7), BANTER con términos en borrador (3.2), EAD del fondo.
- Listas controladas editables: soporte ampliable (P21) y tipo de escritura.
- Rótulos de caja media carta con QR (RF-20, 5.3); se incluye segno 1.6.6 en `vendor/`.

## 2.0.0-a1 · 2026-11-25 · estructura de datos del equipo (Bloque A)

- Un fondo con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería, provisionales; series por nombre sin código (P02 a P08, decisión 8.7).
- Código de referencia con subsección y consecutivo; código anterior conservado (decisión 8.1, P12).
- Ubicación ES-CU-EN con cuerpos y mapa de LED por cuerpo (13 LED por caja, brillo máximo 20 %); verificación en sitio (decisión 8.2, P30, P31).
- Reglas de datos: fechas AAAA-MM-DD y parciales, fecha deducida, fecha final copiada, folios R/V, personas por línea, lugares como rutas; valores originales guardados (P16 a P28).
- Datos sensibles: sugerencia y marca del archivista; la consulta pública los describe sin nombres (P29).
- Cuentas de descriptor y «Descrito por» (preguntas 8.5 y 8.6); plantilla única para Juzgado y Tesorería (P33).

## 1.1.0 · 2026-11-13

- Vista de sala animada según la fotografía del depósito; plano del depósito.

## 1.0.0 · 2026-11-08

- Primera versión: descripción ISAD(G) multinivel, importación de la matriz del Fondo Alcaldía, búsqueda en lenguaje natural, estantería y luces, calidad de datos, bitácora encadenada, respaldos verificables, FUID, CCD, CSV para AtoM, catálogo HTML y JSON.
