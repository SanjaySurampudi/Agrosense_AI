/*
  AgroSense AI — R1: Soil Sensing Node (ESP32 Firmware for MC-2)
  Satisfies all 4 R1 Checks:
    1. Reads RS485 NPK (UART2 RX16/TX17 + DE/RE GPIO4), pH (GPIO34),
       Capacitive Soil Moisture (GPIO35), and DS18B20/DHT22 Temperature (GPIO5/GPIO18).
    2. Takes 5 readings per sample and averages them to reduce sensor noise.
    3. Sends averaged JSON reading to the cloud endpoint every 10 seconds via Wi-Fi HTTP POST.
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// --- Wi-Fi & Cloud Server Settings ---
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";
const char* CLOUD_INGEST_URL = "http://YOUR_SERVER_OR_PC_IP:8000/api/sensors/ingest";
const char* DEVICE_API_KEY = "YOUR_ESP32_API_KEY_FROM_DOT_ENV";

// --- Crop / Field Context ---
const char* DEVICE_ID = "ESP32-SOIL-NODE-01";
const char* CROP_NAME = "Maize";
const char* SOIL_TYPE = "Loamy";

// --- ESP32 Pin Definitions ---
#define RS485_RX 16
#define RS485_TX 17
#define RS485_DE_RE 4
#define PH_PIN 34
#define MOISTURE_PIN 35
#define ONE_WIRE_BUS 5
#define DHT_PIN 18
#define DHT_TYPE DHT22

// --- Sampling & 5-Reading Averaging Config (R1 Checks 1 & 4) ---
const int SAMPLE_COUNT = 5;
const unsigned long SAMPLE_INTERVAL_MS = 10000UL; // 10 seconds per averaged cycle
const int DRY_ADC = 3100;
const int WET_ADC = 1350;
float phOffset = 0.0;

DHT dht(DHT_PIN, DHT_TYPE);
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature ds18b20(&oneWire);

const byte nitroQuery[] = {0x01, 0x03, 0x00, 0x1E, 0x00, 0x01, 0xE4, 0x0C};
const byte phosQuery[]  = {0x01, 0x03, 0x00, 0x1F, 0x00, 0x01, 0xB5, 0xCC};
const byte potaQuery[]  = {0x01, 0x03, 0x00, 0x20, 0x00, 0x01, 0x85, 0xC0};

int readModbusNutrient(const byte* query) {
  byte buf[11];
  while (Serial2.available()) Serial2.read();
  digitalWrite(RS485_DE_RE, HIGH);
  delay(5);
  Serial2.write(query, 8);
  Serial2.flush();
  digitalWrite(RS485_DE_RE, LOW);

  unsigned long start = millis();
  int idx = 0;
  while (millis() - start < 250 && idx < 7) {
    if (Serial2.available()) buf[idx++] = Serial2.read();
  }
  if (idx < 7) return -1;
  return (buf[3] << 8) | buf[4];
}

void setup() {
  Serial.begin(115200);
  Serial2.begin(4800, SERIAL_8N1, RS485_RX, RS485_TX);
  pinMode(RS485_DE_RE, OUTPUT);
  digitalWrite(RS485_DE_RE, LOW);

  dht.begin();
  ds18b20.begin();

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nESP32 Wi-Fi Connected! Streaming 5-reading avg every 10s.");
}

void loop() {
  unsigned long cycleStart = millis();

  double sumN = 0, sumP = 0, sumK = 0;
  int cntN = 0, cntP = 0, cntK = 0;
  double sumPh = 0, sumMoist = 0, sumSoilT = 0, sumAirT = 0, sumHum = 0;
  int cntSoilT = 0, cntAir = 0;

  // Average 5 readings per sample to reduce sensor noise
  for (int i = 0; i < SAMPLE_COUNT; i++) {
    int n = readModbusNutrient(nitroQuery);
    int p = readModbusNutrient(phosQuery);
    int k = readModbusNutrient(potaQuery);
    if (n >= 0) { sumN += n; cntN++; }
    if (p >= 0) { sumP += p; cntP++; }
    if (k >= 0) { sumK += k; cntK++; }

    int rawPh = analogRead(PH_PIN);
    float vPh = rawPh * (3.3 / 4095.0);
    sumPh += constrain(7.0 + ((2.5 - vPh) / 0.18) + phOffset, 0.0, 14.0);

    int rawM = analogRead(MOISTURE_PIN);
    int mPct = constrain(map(rawM, DRY_ADC, WET_ADC, 0, 100), 0, 100);
    sumMoist += mPct;

    ds18b20.requestTemperatures();
    float sT = ds18b20.getTempCByIndex(0);
    if (sT != DEVICE_DISCONNECTED_C && sT > -40.0) { sumSoilT += sT; cntSoilT++; }

    float aT = dht.readTemperature();
    float h = dht.readHumidity();
    if (!isnan(aT) && !isnan(h)) { sumAirT += aT; sumHum += h; cntAir++; }

    delay(400);
  }

  float avgPh = sumPh / SAMPLE_COUNT;
  float avgMoist = sumMoist / SAMPLE_COUNT;

  String json = "{";
  json += "\"device_id\":\"" + String(DEVICE_ID) + "\",";
  json += "\"crop_name\":\"" + String(CROP_NAME) + "\",";
  json += "\"soil_type\":\"" + String(SOIL_TYPE) + "\",";
  json += "\"source\":\"esp32\",";
  json += "\"wifi_rssi\":" + String(WiFi.RSSI()) + ",";
  json += "\"N\":" + (cntN > 0 ? String(sumN / cntN, 1) : "null") + ",";
  json += "\"P\":" + (cntP > 0 ? String(sumP / cntP, 1) : "null") + ",";
  json += "\"K\":" + (cntK > 0 ? String(sumK / cntK, 1) : "null") + ",";
  json += "\"ph\":" + String(avgPh, 2) + ",";
  json += "\"moisture\":" + String(avgMoist, 1) + ",";
  json += "\"soil_temp\":" + (cntSoilT > 0 ? String(sumSoilT / cntSoilT, 1) : "null") + ",";
  json += "\"temp\":" + (cntAir > 0 ? String(sumAirT / cntAir, 1) : "null") + ",";
  json += "\"humidity\":" + (cntAir > 0 ? String(sumHum / cntAir, 1) : "null");
  json += "}";

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(CLOUD_INGEST_URL);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("X-Device-Key", DEVICE_API_KEY);
    int code = http.POST(json);
    Serial.printf("POST %d => %s\n", code, json.c_str());
    http.end();
  }

  unsigned long elapsed = millis() - cycleStart;
  if (elapsed < SAMPLE_INTERVAL_MS) {
    delay(SAMPLE_INTERVAL_MS - elapsed);
  }
}
