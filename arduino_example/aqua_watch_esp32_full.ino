/*
 * AquaWatch ESP32 - Complete Water Monitoring System
 *
 * This sketch reads both water level and clarity sensors and sends data to Django backend
 * Compatible with ESP32
 *
 * Required sLibraries:
 * - WiFi (built-in ESP32)
 * - HTTPClient (built-in ESP32)
 * - ArduinoJson (by Benoit Blanchon) - Install via Arduino IDE Library Manager
 *
 * Hardware Requirements:
 * - ESP32 development board
 * - Water level sensor (analog output)
 * - Water clarity/turbidity sensor (analog output)
 * - Optional: LED for status indication
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// ========== CONFIGURATION ==========
// WiFi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Django server configuration
const char* serverIP = "http://10.114.234.251";  // e.g., "192.168.1.100"
const char* serverPort = "8000";  // Django default port
const char* apiKey = "305556bc-9b55-42e5-b433-373c1e0699ac";

// Sensor pins
const int waterLevelPin = 34;    // GPIO 34 (ADC1) for water level sensor
const int waterClarityPin = 35;  // GPIO 35 (ADC1) for clarity sensor
const int statusLedPin = 2;      // GPIO 2 for status LED (built-in LED on most ESP32 boards)

// Timing configuration
const unsigned long readingInterval = 30000;  // Send data every 30 seconds
const unsigned long wifiReconnectInterval = 5000;  // Retry WiFi every 5 seconds

// Location identifier
const char* location = "Main Reservoir";

// ========== VARIABLES ==========
unsigned long lastReading = 0;
unsigned long lastWiFiCheck = 0;
bool wifiConnected = false;

// ========== SETUP ==========
void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n=== AquaWatch ESP32 Water Monitoring System ===");

  // Initialize pins
  pinMode(waterLevelPin, INPUT);
  pinMode(waterClarityPin, INPUT);
  pinMode(statusLedPin, OUTPUT);
  digitalWrite(statusLedPin, LOW);

  // Connect to WiFi
  connectToWiFi();

  Serial.println("Setup complete. Starting monitoring...\n");
}

// ========== MAIN LOOP ==========
void loop() {
  // Check WiFi connection periodically
  if (millis() - lastWiFiCheck >= wifiReconnectInterval) {
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("WiFi disconnected. Reconnecting...");
      connectToWiFi();
    }
    lastWiFiCheck = millis();
  }

  // Check if it's time to take readings
  if (millis() - lastReading >= readingInterval && wifiConnected) {
    // Read sensors
    float waterLevel = readWaterLevelSensor();
    float waterClarity = readWaterClaritySensor();

    // Display readings
    Serial.println("=== Sensor Readings ===");
    Serial.print("Water Level: ");
    Serial.print(waterLevel);
    Serial.println("%");
    Serial.print("Water Clarity: ");
    Serial.print(waterClarity);
    Serial.println("%");
    Serial.println();

    // Send data to server
    bool levelSuccess = sendWaterLevelData(waterLevel, location);
    bool claritySuccess = sendWaterClarityData(waterClarity, location);

    // Status indication
    if (levelSuccess && claritySuccess) {
      Serial.println("✓ All data sent successfully!\n");
      blinkLED(3, 200);  // 3 quick blinks for success
    } else {
      Serial.println("✗ Some data failed to send\n");
      blinkLED(2, 500);  // 2 slow blinks for partial failure
    }

    lastReading = millis();
  }

  // Small delay to prevent watchdog issues
  delay(100);
}

// ========== SENSOR READING FUNCTIONS ==========

float readWaterLevelSensor() {
  // Read analog value (0-4095 for ESP32)
  int rawValue = analogRead(waterLevelPin);

  // Convert to percentage
  // Adjust these values based on your sensor calibration
  // For a typical water level sensor:
  // - 0 = sensor not in water
  // - 4095 = sensor fully submerged
  float percentage = map(rawValue, 0, 4095, 0, 100);

  // Ensure value is within bounds
  percentage = constrain(percentage, 0, 100);

  return percentage;
}

float readWaterClaritySensor() {
  // Read analog value (0-4095 for ESP32)
  int rawValue = analogRead(waterClarityPin);

  // Convert to clarity percentage
  // For turbidity sensors, higher voltage often means clearer water
  // Adjust calibration based on your specific sensor
  // Example: if sensor outputs 0V=clear (100%), 3.3V=turbid (0%)
  float percentage = map(rawValue, 0, 4095, 0, 100);

  // For some sensors, you might need to invert the reading:
  // percentage = 100 - map(rawValue, 0, 4095, 0, 100);

  // Ensure value is within bounds
  percentage = constrain(percentage, 0, 100);

  return percentage;
}

// ========== WIFI FUNCTIONS ==========

void connectToWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(ssid);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
    blinkLED(1, 100);  // Quick blink during connection attempt
  }

  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    Serial.println();
    Serial.print("✓ Connected! IP address: ");
    Serial.println(WiFi.localIP());
    Serial.print("Signal strength (RSSI): ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
    digitalWrite(statusLedPin, HIGH);  // Solid LED when connected
  } else {
    wifiConnected = false;
    Serial.println();
    Serial.println("✗ WiFi connection failed!");
    Serial.println("Please check your credentials and try again.");
    blinkLED(5, 300);  // 5 blinks for failure
  }
}

// ========== DATA SENDING FUNCTIONS ==========

bool sendWaterLevelData(float level, const char* location) {
  if (!wifiConnected) {
    Serial.println("Cannot send data: WiFi not connected");
    return false;
  }

  // Validate level
  if (level < 0 || level > 100) {
    Serial.println("Error: Invalid water level (must be 0-100)");
    return false;
  }

  // Create JSON document
  StaticJsonDocument<256> doc;
  doc["api_key"] = apiKey;
  doc["level"] = level;
  doc["location"] = location;
  doc["notes"] = "ESP32 water level reading";

  // Serialize JSON
  String jsonString;
  serializeJson(doc, jsonString);

  // Build URL
  String url = "http://" + String(serverIP) + ":" + String(serverPort) + "/api/water-level/submit/";

  Serial.print("Sending water level to: ");
  Serial.println(url);
  Serial.print("JSON: ");
  Serial.println(jsonString);

  // Send HTTP POST request
  HTTPClient http;
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  int httpResponseCode = http.POST(jsonString);

  // Process response
  bool success = false;
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("Response code: ");
    Serial.println(httpResponseCode);
    Serial.print("Response: ");
    Serial.println(response);

    // Parse response
    StaticJsonDocument<256> responseDoc;
    DeserializationError error = deserializeJson(responseDoc, response);

    if (!error && responseDoc["success"] == true) {
      success = true;
    } else {
      Serial.print("Error in response: ");
      if (error) {
        Serial.println(error.c_str());
      } else {
        Serial.println(responseDoc["error"].as<String>());
      }
    }
  } else {
    Serial.print("HTTP Error: ");
    Serial.println(httpResponseCode);
    Serial.print("Error: ");
    Serial.println(http.errorToString(httpResponseCode));
  }

  http.end();
  return success;
}

bool sendWaterClarityData(float clarity, const char* location) {
  if (!wifiConnected) {
    Serial.println("Cannot send data: WiFi not connected");
    return false;
  }

  // Validate clarity
  if (clarity < 0 || clarity > 100) {
    Serial.println("Error: Invalid water clarity (must be 0-100)");
    return false;
  }

  // Create JSON document
  StaticJsonDocument<256> doc;
  doc["api_key"] = apiKey;
  doc["clarity"] = clarity;
  doc["location"] = location;
  doc["notes"] = "ESP32 water clarity reading";

  // Serialize JSON
  String jsonString;
  serializeJson(doc, jsonString);

  // Build URL
  String url = "http://" + String(serverIP) + ":" + String(serverPort) + "/api/water-clarity/submit/";

  Serial.print("Sending water clarity to: ");
  Serial.println(url);
  Serial.print("JSON: ");
  Serial.println(jsonString);

  // Send HTTP POST request
  HTTPClient http;
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  int httpResponseCode = http.POST(jsonString);

  // Process response
  bool success = false;
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("Response code: ");
    Serial.println(httpResponseCode);
    Serial.print("Response: ");
    Serial.println(response);

    // Parse response
    StaticJsonDocument<256> responseDoc;
    DeserializationError error = deserializeJson(responseDoc, response);

    if (!error && responseDoc["success"] == true) {
      success = true;
    } else {
      Serial.print("Error in response: ");
      if (error) {
        Serial.println(error.c_str());
      } else {
        Serial.println(responseDoc["error"].as<String>());
      }
    }
  } else {
    Serial.print("HTTP Error: ");
    Serial.println(httpResponseCode);
    Serial.print("Error: ");
    Serial.println(http.errorToString(httpResponseCode));
  }

  http.end();
  return success;
}

// ========== UTILITY FUNCTIONS ==========

void blinkLED(int times, int delayMs) {
  for (int i = 0; i < times; i++) {
    digitalWrite(statusLedPin, HIGH);
    delay(delayMs);
    digitalWrite(statusLedPin, LOW);
    if (i < times - 1) {  // Don't delay after last blink
      delay(delayMs);
    }
  }
}

// Optional: Averaged sensor reading for more stable values
float readSensorAveraged(int pin, int samples = 10) {
  long sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(pin);
    delay(10);
  }
  int average = sum / samples;
  return average;
}

// Optional: Function to put ESP32 into deep sleep between readings (saves power)
void enterDeepSleep(unsigned long seconds) {
  Serial.println("Entering deep sleep...");
  Serial.flush();
  esp_sleep_enable_timer_wakeup(seconds * 1000000);  // Convert to microseconds
  esp_deep_sleep_start();
}
