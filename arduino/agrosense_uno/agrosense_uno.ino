/*
  AgroSense AI — Arduino Uno R3 USB Serial Sketch
  Reads Soil NPK (RS485 Modbus), Analog pH (A0), Capacitive Moisture (A1),
  DS18B20 Soil Temp (D5), and DHT22 Air Temp & Humidity (D6).

  If any individual sensor is disconnected or fails to respond, this sketch sends
  JSON `null` for that sensor so the website displays "No data" instead of fake numbers.
*/

#include <SoftwareSerial.h>
#include <DHT.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Pin Definitions for Arduino Uno
#define NPK_RX_PIN 2      // Connect to MAX485 RO
#define NPK_TX_PIN 3      // Connect to MAX485 DI
#define NPK_DE_RE_PIN 4   // Connect to MAX485 DE + RE
#define PH_PIN A0         // Analog pH probe (optional)
#define MOISTURE_PIN A1   // Capacitive Soil Moisture v1.2
#define DS18B20_PIN 5     // 1-Wire Soil Temp (4.7k pull-up to 5V)
#define DHT_PIN 6         // DHT22 Air Temp & Humidity
#define DHT_TYPE DHT22

SoftwareSerial npkSerial(NPK_RX_PIN, NPK_TX_PIN);
DHT dht(DHT_PIN, DHT_TYPE);
OneWire oneWire(DS18B20_PIN);
DallasTemperature soilTempSensor(&oneWire);
LiquidCrystal_I2C lcd(0x27, 16, 2);

// Standard 7-in-1 / 3-in-1 RS485 NPK Modbus RTU query (registers 0x001E..0x0020)
const byte npkQuery[] = {0x01, 0x03, 0x00, 0x1E, 0x00, 0x03, 0x65, 0xCD};

// Calibration constants for Capacitive Moisture sensor (adjust for your probe)
const int DRY_ADC = 620;
const int WET_ADC = 260;

// Change crop/soil defaults as needed (can also be overridden in Live Monitoring UI)
const char* CROP_NAME = "Maize";
const char* SOIL_TYPE = "Sandy";

void setup() {
  Serial.begin(9600);
  npkSerial.begin(9600);
  pinMode(NPK_DE_RE_PIN, OUTPUT);
  digitalWrite(NPK_DE_RE_PIN, LOW);

  dht.begin();
  soilTempSensor.begin();

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("AgroSense Uno");
  lcd.setCursor(0, 1);
  lcd.print("USB Serial Ready");
}

bool readNPK(int &nVal, int &pVal, int &kVal) {
  byte values[11];
  digitalWrite(NPK_DE_RE_PIN, HIGH);
  delay(10);
  npkSerial.write(npkQuery, sizeof(npkQuery));
  npkSerial.flush();
  digitalWrite(NPK_DE_RE_PIN, LOW);

  unsigned long start = millis();
  int idx = 0;
  while (millis() - start < 500 && idx < 11) {
    if (npkSerial.available()) {
      values[idx++] = npkSerial.read();
    }
  }
  if (idx < 9 || values[0] != 0x01 || values[1] != 0x03) {
    return false; // NPK sensor not connected / no response -> send null
  }
  nVal = (values[3] << 8) | values[4];
  pVal = (values[5] << 8) | values[6];
  kVal = (values[7] << 8) | values[8];
  return true;
}

bool readMoisture(float &moisturePct) {
  int raw = analogRead(MOISTURE_PIN);
  // If pin is floating near 0 or 1023 (unconnected/shorted), treat as no data
  if (raw <= 10 || raw >= 1015) {
    return false;
  }
  float pct = map(raw, DRY_ADC, WET_ADC, 0, 100);
  moisturePct = constrain(pct, 0.0, 100.0);
  return true;
}

bool readPH(float &phVal) {
  int raw = analogRead(PH_PIN);
  if (raw <= 10 || raw >= 1015) {
    return false; // Unconnected analog pH pin -> send null
  }
  float voltage = raw * (5.0 / 1023.0);
  // Standard neutral-offset linear calibration (calibrate against pH 4.0 & 7.0 buffers)
  phVal = 7.0 + ((2.5 - voltage) / 0.18);
  if (phVal < 3.0 || phVal > 10.0) return false;
  return true;
}

void checkIncomingLCD() {
  if (Serial.available()) {
    String reply = Serial.readStringUntil('\n');
    reply.trim();
    if (reply.startsWith("LCD:")) {
      String body = reply.substring(4);
      int sep = body.indexOf('|');
      String line1 = sep > 0 ? body.substring(0, sep) : body;
      String line2 = sep > 0 ? body.substring(sep + 1) : "";
      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print(line1.substring(0, 16));
      lcd.setCursor(0, 1);
      lcd.print(line2.substring(0, 16));
    }
  }
}

void loop() {
  int nVal = 0, pVal = 0, kVal = 0;
  bool hasNPK = readNPK(nVal, pVal, kVal);

  float moisturePct = 0.0;
  bool hasMoisture = readMoisture(moisturePct);

  float phVal = 0.0;
  bool hasPH = readPH(phVal);

  soilTempSensor.requestTemperatures();
  float soilTemp = soilTempSensor.getTempCByIndex(0);
  bool hasSoilTemp = (soilTemp != DEVICE_DISCONNECTED_C && soilTemp > -20.0 && soilTemp < 80.0);

  float airTemp = dht.readTemperature();
  float humidity = dht.readHumidity();
  bool hasDHT = (!isnan(airTemp) && !isnan(humidity));

  // Build JSON payload (any disconnected sensor outputs `null`!)
  Serial.print("{\"device_id\":\"ARDUINO-UNO-USB\",\"crop\":\"");
  Serial.print(CROP_NAME);
  Serial.print("\",\"soil_type\":\"");
  Serial.print(SOIL_TYPE);
  Serial.print("\",\"N\":");
  if (hasNPK) Serial.print(nVal); else Serial.print("null");
  Serial.print(",\"P\":");
  if (hasNPK) Serial.print(pVal); else Serial.print("null");
  Serial.print(",\"K\":");
  if (hasNPK) Serial.print(kVal); else Serial.print("null");
  Serial.print(",\"ph\":");
  if (hasPH) Serial.print(phVal, 2); else Serial.print("null");
  Serial.print(",\"moisture\":");
  if (hasMoisture) Serial.print(moisturePct, 1); else Serial.print("null");
  Serial.print(",\"soil_temp\":");
  if (hasSoilTemp) Serial.print(soilTemp, 1); else Serial.print("null");
  Serial.print(",\"temp\":");
  if (hasDHT) Serial.print(airTemp, 1); else Serial.print("null");
  Serial.print(",\"humidity\":");
  if (hasDHT) Serial.print(humidity, 1); else Serial.print("null");
  Serial.println("}");

  // Wait 5 seconds while listening for AI reply from localhost
  for (int i = 0; i < 50; i++) {
    checkIncomingLCD();
    delay(100);
  }
}
