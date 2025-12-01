/*
 * AquaWatch - Water Clarity Data Sender
 *
 * This sketch reads water clarity from a sensor and sends it to the Django backend
 * Compatible with ESP8266 and ESP32
 *
 * Required Libraries:
 * - ESP8266WiFi (for ESP8266) or WiFi (for ESP32)
 * - ArduinoJson (by Benoit Blanchon)
 * - ESP8266HTTPClient (for ESP8266) or HTTPClient (for ESP32)
 */

// Uncomment the appropriate board
// #define ESP8266_BOARD
#define ESP32_BOARD

#ifdef ESP8266_BOARD
  #include <ESP8266WiFi.h>
  #include <ESP8266HTTPClient.h>
  #include <WiFiClient.h>
#elif defined(ESP32_BOARD)
  #include <WiFi.h>
  #include <HTTPClient.h>
#endif

#include <ArduinoJson.h>

// ========== CONFIGURATION ==========
// WiFi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Django server configuration
const char* serverUrl = "http://YOUR_SERVER_IP:8000/api/water-clarity/submit/";
const char* apiKey = "arduino_secret_key_2024";

// Sensor configuration
const int waterClarityPin = A0;  // Analog pin for water clarity sensor
const int readingInterval = 30000;  // Send data every 30 seconds (milliseconds)

// Location identifier
const char* location = "Main Reservoir";

// ========== VARIABLES ==========
unsigned long lastReading = 0;

// ========== SETUP ==========
void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n=== AquaWatch Water Clarity Sender ===");

  // Connect to WiFi
  connectToWiFi();

  // Initialize sensor pin
  pinMode(waterClarityPin, INPUT);

  Serial.println("Setup complete. Starting readings...\n");
}

// ========== MAIN LOOP ==========
void loop() {
  // Check WiFi connection
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectToWiFi();
  }

  // Check if it's time to take a reading
  if (millis() - lastReading >= readingInterval) {
    // Read sensor
    int sensorValue = analogRead(waterClarityPin);

    // Convert to clarity percentage
    // For turbidity sensors, higher voltage often means clearer water
    // Adjust based on your sensor specifications
    float waterClarity = map(sensorValue, 0, 1023, 0, 100);

    // For some sensors, you might need to invert the reading:
    // float waterClarity = 100 - map(sensorValue, 0, 1023, 0, 100);

    Serial.print("Sensor reading: ");
    Serial.print(sensorValue);
    Serial.print(" -> Water clarity: ");
    Serial.print(waterClarity);
    Serial.println("%");

    // Send to server
    bool success = sendWaterClarityData(waterClarity, location);

    if (success) {
      Serial.println("✓ Data sent successfully!\n");
    } else {
      Serial.println("✗ Failed to send data\n");
    }

    lastReading = millis();
  }

  delay(1000); // Small delay to prevent watchdog issues
}

// ========== FUNCTIONS ==========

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
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.print("✓ Connected! IP address: ");
    Serial.println(WiFi.localIP());
    Serial.print("Signal strength (RSSI): ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
  } else {
    Serial.println();
    Serial.println("✗ WiFi connection failed!");
    Serial.println("Please check your credentials and try again.");
  }
}

bool sendWaterClarityData(float clarity, const char* location) {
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
  doc["notes"] = "Arduino clarity reading";

  // Serialize JSON
  String jsonString;
  serializeJson(doc, jsonString);

  Serial.print("Sending JSON: ");
  Serial.println(jsonString);

  // Create HTTP client
  #ifdef ESP8266_BOARD
    WiFiClient client;
    HTTPClient http;
    http.begin(client, serverUrl);
  #elif defined(ESP32_BOARD)
    HTTPClient http;
    http.begin(serverUrl);
  #endif

  http.addHeader("Content-Type", "application/json");

  // Send POST request
  int httpResponseCode = http.POST(jsonString);

  // Check response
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

// Optional: Function to read sensor with averaging for more stable readings
float readWaterClarityAveraged(int samples = 10) {
  long sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(waterClarityPin);
    delay(10);
  }
  int average = sum / samples;
  return map(average, 0, 1023, 0, 100);
}
