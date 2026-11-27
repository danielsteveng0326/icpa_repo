/*
  SGD Acervo — controlador de luces de estantería (v1)
  ----------------------------------------------------
  Placas probadas por diseño: ESP32 DevKit, Arduino Nano/Uno, Raspberry Pi Pico
  (núcleo arduino-pico). Tira direccionable WS2812B / SK6812 a 5 V.

  Recibe órdenes de texto por USB (115200 baudios), una por línea:
    PING                          -> PONG SGD-LED <num_leds>
    CLR                           apaga todo
    BRI <0-255>                   brillo global
    SET <ini> <cant> <R> <G> <B>  enciende un tramo
    BLK <ini> <cant> <R> <G> <B> <ms>  tramo que parpadea
    SHOW                          aplica los cambios
    DEMO                          recorrido de prueba
  Responde OK u ERR <motivo>.

  Con ESP32 y USAR_WIFI = 1, las mismas órdenes llegan por HTTP POST a /cmd
  (campo "c", órdenes separadas por salto de línea) dentro de la red local.
  No usa internet.

  Seguridad eléctrica: alimente la tira con una fuente de 5 V aparte, una la tierra
  (GND) de la fuente con la de la placa, ponga una resistencia de 330 Ω en la línea
  de datos y un condensador de 1000 µF en la entrada de la tira.

  Biblioteca requerida: Adafruit NeoPixel (Administrador de bibliotecas de Arduino).
*/
#include <Adafruit_NeoPixel.h>

// ---------------- Ajustes ----------------
#define PIN_DATOS     5      // ESP32: GPIO5 · Nano: D6 · Pico: GP2  (ajuste a su cableado)
#define NUM_LEDS      1350   // 5 cuerpos x 270 LED (13 por caja, 54 por entrepaño); ajuste a su tira
#define BRILLO_INICIO 51     // máximo 20 % (51 de 255): salvaguarda de conservación
#define USAR_WIFI     0      // 1 solo en ESP32
#define WIFI_RED      "RED_LOCAL_ICPA"
#define WIFI_CLAVE    "cambiar"   // no suba este archivo con la clave real a ningún repositorio
// -----------------------------------------

Adafruit_NeoPixel tira(NUM_LEDS, PIN_DATOS, NEO_GRB + NEO_KHZ800);

struct Parpadeo { uint16_t ini, cant; uint32_t color; uint16_t ms; bool on; uint32_t ultimo; };
const uint8_t MAX_PARPADEOS = 12;
Parpadeo parpadeos[MAX_PARPADEOS];
uint8_t nParpadeos = 0;
String linea;

#if USAR_WIFI
  #include <WiFi.h>
  #include <WebServer.h>
  WebServer servidor(80);
#endif

void pintarTramo(uint16_t ini, uint16_t cant, uint32_t color) {
  for (uint16_t i = ini; i < ini + cant && i < NUM_LEDS; i++) tira.setPixelColor(i, color);
}

String ejecutar(String orden) {
  orden.trim();
  if (orden.length() == 0) return "";
  int a[6] = {0, 0, 0, 0, 0, 0};
  char cmd[6] = {0};
  int n = sscanf(orden.c_str(), "%5s %d %d %d %d %d %d", cmd, &a[0], &a[1], &a[2], &a[3], &a[4], &a[5]);
  String c = String(cmd);
  if (c == "PING") return "PONG SGD-LED " + String(NUM_LEDS);
  if (c == "CLR") { tira.clear(); nParpadeos = 0; return "OK"; }
  if (c == "SHOW") { tira.show(); return "OK"; }
  if (c == "BRI" && n >= 2) { tira.setBrightness(constrain(a[0], 0, 51)); return "OK"; }  // tope del 20 %
  if (c == "SET" && n >= 6) { pintarTramo(a[0], a[1], tira.Color(a[2], a[3], a[4])); return "OK"; }
  if (c == "BLK" && n >= 7) {
    if (nParpadeos >= MAX_PARPADEOS) return "ERR demasiados parpadeos";
    parpadeos[nParpadeos++] = { (uint16_t)a[0], (uint16_t)a[1], tira.Color(a[2], a[3], a[4]), (uint16_t)max(100, a[5]), true, millis() };
    pintarTramo(a[0], a[1], tira.Color(a[2], a[3], a[4]));
    return "OK";
  }
  if (c == "DEMO") {
    for (uint16_t i = 0; i < NUM_LEDS; i++) { tira.clear(); pintarTramo(i, 3, tira.Color(24, 201, 100)); tira.show(); delay(15); }
    tira.clear(); tira.show();
    return "OK";
  }
  return "ERR orden desconocida";
}

void atenderParpadeos() {
  uint32_t ahora = millis();
  bool cambio = false;
  for (uint8_t i = 0; i < nParpadeos; i++) {
    Parpadeo &p = parpadeos[i];
    if (ahora - p.ultimo >= p.ms) {
      p.on = !p.on; p.ultimo = ahora; cambio = true;
      pintarTramo(p.ini, p.cant, p.on ? p.color : 0);
    }
  }
  if (cambio) tira.show();
}

#if USAR_WIFI
void manejarCmd() {
  String cuerpo = servidor.arg("c");
  String respuesta = "";
  int desde = 0;
  while (desde <= (int)cuerpo.length()) {
    int fin = cuerpo.indexOf('\n', desde);
    if (fin < 0) fin = cuerpo.length();
    String r = ejecutar(cuerpo.substring(desde, fin));
    if (r.length()) respuesta = r;
    desde = fin + 1;
  }
  servidor.send(200, "text/plain", respuesta);
}
#endif

void setup() {
  Serial.begin(115200);
  tira.begin();
  tira.setBrightness(BRILLO_INICIO);
  tira.clear();
  tira.show();
#if USAR_WIFI
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_RED, WIFI_CLAVE);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  servidor.on("/cmd", HTTP_POST, manejarCmd);
  servidor.begin();
#endif
  Serial.println("SGD-LED listo");
}

void loop() {
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\n') { String r = ejecutar(linea); if (r.length()) Serial.println(r); linea = ""; }
    else if (ch != '\r' && linea.length() < 80) linea += ch;
  }
#if USAR_WIFI
  servidor.handleClient();
#endif
  atenderParpadeos();
}
