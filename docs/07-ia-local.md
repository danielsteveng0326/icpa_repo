# IA local

## Qué hace y qué no hace

El modelo de lenguaje pequeño (SLM) **solo interpreta la pregunta**. Recibe, por ejemplo, *«¿Dónde están las querellas por invasión de tierras en Vallejuelo de 1910 a 1915?»* y devuelve un JSON con esquema fijo:

```json
{ "palabras_clave": ["querella", "invasion", "tierra", "vallejuelo"],
  "anio_desde": 1910, "anio_hasta": 1915, "fondo": null,
  "accion": "ubicar", "respuesta_corta": "Querellas por tierras en Vallejuelo, 1910-1915" }
```

Con esas palabras el sistema busca en la base de datos, agrupa los resultados por caja y enciende la estantería. **La respuesta que ve el usuario («Caja 1, entrepaño 1, estante 2A…») se arma con los datos, no con el modelo**, así que el modelo no puede inventar una ubicación ni un documento.

Si el modelo no está disponible o tarda más de lo configurado, el sistema usa el **intérprete por reglas**, que entiende años, rangos («entre 1930 y 1940»), décadas («los años 50»), siglos, subsecciones («del juzgado», «de la tesorería») y preguntas de conteo («¿cuántos…?») y responde al instante. Por eso la IA es una mejora opcional, nunca un punto único de falla.

## Motores compatibles (todos locales)

| Motor | Dirección típica | Dónde corre |
|---|---|---|
| Intérprete por reglas | — | Siempre disponible, sin modelo |
| llama.cpp (`llama-server`) u otro servidor compatible con la API de OpenAI | `http://127.0.0.1:8080` | El mismo equipo o uno de la red local |
| Ollama | `http://127.0.0.1:11434` | Raspberry Pi o equipos con Windows 10/11, macOS o Linux |

El cliente usa la salida estructurada de cada motor (esquema JSON) y temperatura 0, para respuestas estables.

## Modelos sugeridos

Modelos de instrucción de 0,5 a 1,7 mil millones de parámetros con buen español, cuantizados a 4 bits (formato GGUF), por ejemplo de las familias Qwen 2.5/Qwen 3 o Gemma 3 de 1B. Ocupan entre 0,4 y 1,2 GB de memoria. Elija la versión pequeña más reciente disponible al momento de instalar y pruébela con el botón *Interpretar* del panel de IA, que mide la latencia real.

## Rendimiento esperado (estimaciones a verificar en sitio)

| Equipo | Modelo de ~0,5 B | Modelo de ~1,5 B |
|---|---|---|
| HP ProLiant ML110 Gen9 (Xeon E5-2603 v3, 1,6 GHz, sin GPU) | segundos | decenas de segundos |
| Raspberry Pi 5, 8 GB | pocos segundos | del orden de 10 s o más |
| Estación con GPU en la red local | menos de 1 s | menos de 1 s |

Son órdenes de magnitud, no mediciones: el panel de IA muestra el tiempo real de cada prueba. Si el tiempo no es aceptable para el público, deje el intérprete por reglas como predeterminado y use el modelo solo en la oficina.

## Instalación

### Opción 1: llama.cpp en el servidor Windows

1. En un equipo con internet, descargue del repositorio oficial de llama.cpp (GitHub) el binario precompilado para Windows x64 con CPU, y un modelo pequeño en formato GGUF.
2. Copie ambos al servidor, por ejemplo en `D:\IA\`.
3. Arranque el servidor del modelo:

   ```
   D:\IA\llama-server.exe -m D:\IA\modelo.gguf --host 127.0.0.1 --port 8080 -c 2048 -t 6
   ```

4. En *IA local*, elija «llama.cpp / servidor local compatible OpenAI», dirección `http://127.0.0.1:8080`, y pulse *Interpretar*.

No hay garantía de que los binarios actuales de llama.cpp funcionen en Windows Server 2012 R2; si no arrancan, use la opción 2.

### Opción 2: Ollama en una Raspberry Pi 5 (o equipo de la red)

```
curl -fsSL https://ollama.com/install.sh | sh     # una sola vez, con internet
ollama pull qwen2.5:0.5b                          # o el modelo pequeño elegido
sudo systemctl edit ollama   # agregar: [Service]  Environment="OLLAMA_HOST=0.0.0.0"
```

Desconecte después el equipo de internet. En *IA local*, elija «Ollama», dirección `http://<ip-de-la-pi>:11434` y el nombre del modelo.

## Uso futuro: extracción desde digitalizaciones

El mismo principio (la IA propone, un humano valida) sirve para el siguiente paso del proyecto: OCR local con Tesseract y un modelo de visión local que proponga borradores de descripción a partir de las digitalizaciones. Esos borradores entrarían como «clasificación propuesta» y pasarían por el panel de calidad antes de publicarse.
