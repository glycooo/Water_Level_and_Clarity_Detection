# Arduino Integration Guide

This guide explains how to integrate your Arduino device with the AquaWatch Django backend to send water level data in real-time.

## API Endpoint

**URL:** `http://your-server-ip:port/api/water-level/submit/`

**Method:** POST

**Content-Type:** application/json

## API Key

The default API key is: `arduino_secret_key_2024`

You can change this in `aqua_watch/settings.py`:
```python
ARDUINO_API_KEY = 'your_custom_key_here'
```

## Request Format

### JSON Format (Recommended)
```json
{
    "api_key": "arduino_secret_key_2024",
    "level": 75.5,
    "location": "Main Reservoir",
    "notes": "Optional notes about this reading"
}
```

### Required Fields
- `api_key`: Your API key for authentication
- `level`: Water level percentage (0-100, float)

### Optional Fields
- `location`: Location identifier (default: "Main Reservoir")
- `notes`: Additional notes (default: empty string)

## Response Format

### Success Response (201 Created)
```json
{
    "success": true,
    "message": "Water level reading saved successfully",
    "data": {
        "id": 1,
        "level": 75.5,
        "timestamp": "2024-01-15T10:30:00.123456Z",
        "location": "Main Reservoir"
    }
}
```

### Error Responses

**Invalid API Key (401)**
```json
{
    "success": false,
    "error": "Invalid API key"
}
```

**Missing Field (400)**
```json
{
    "success": false,
    "error": "Missing required field: level"
}
```

**Invalid Level (400)**
```json
{
    "success": false,
    "error": "Level must be between 0 and 100"
}
```

## Arduino Code Example

Here's a basic example using ESP8266/ESP32 with WiFi:

```cpp
#include <ESP8266WiFi.h>  // For ESP8266
// #include <WiFi.h>      // For ESP32
#include <ArduinoJson.h>
#include <HTTPClient.h>   // For ESP32
// For ESP8266, use: #include <ESP8266HTTPClient.h>

// WiFi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Django server details
const char* serverUrl = "http://YOUR_SERVER_IP:8000/api/water-level/submit/";
const char* apiKey = "arduino_secret_key_2024";

// Water level sensor pin (analog pin for sensor reading)
const int waterLevelPin = A0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  // Connect to WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected! IP address: ");
  Serial.println(WiFi.localIP());
}

void loop() {
  // Read water level sensor
  int sensorValue = analogRead(waterLevelPin);
  
  // Convert to percentage (adjust based on your sensor)
  // Example: if sensor reads 0-1023, map to 0-100%
  float waterLevel = map(sensorValue, 0, 1023, 0, 100);
  
  // Send data to server
  sendWaterLevelData(waterLevel, "Main Reservoir");
  
  // Wait 30 seconds before next reading
  delay(30000);
}

void sendWaterLevelData(float level, String location) {
  // Create JSON object
  StaticJsonDocument<200> doc;
  doc["api_key"] = apiKey;
  doc["level"] = level;
  doc["location"] = location;
  doc["notes"] = "Arduino reading";
  
  // Serialize JSON
  String jsonString;
  serializeJson(doc, jsonString);
  
  // For ESP8266
  WiFiClient client;
  HTTPClient http;
  
  // For ESP32, use:
  // HTTPClient http;
  
  http.begin(client, serverUrl);
  http.addHeader("Content-Type", "application/json");
  
  int httpResponseCode = http.POST(jsonString);
  
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.println("Response code: " + String(httpResponseCode));
    Serial.println("Response: " + response);
    
    if (httpResponseCode == 201) {
      Serial.println("✓ Data sent successfully!");
    }
  } else {
    Serial.println("Error sending data: " + String(httpResponseCode));
  }
  
  http.end();
}
```

## Arduino Code Example (Simpler - Using URL Parameters)

If your Arduino doesn't support JSON easily, you can use URL-encoded form data:

```cpp
#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>

const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* serverUrl = "http://YOUR_SERVER_IP:8000/api/water-level/submit/";
const char* apiKey = "arduino_secret_key_2024";

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("Connected!");
}

void loop() {
  int sensorValue = analogRead(A0);
  float waterLevel = map(sensorValue, 0, 1023, 0, 100);
  
  WiFiClient client;
  HTTPClient http;
  http.begin(client, serverUrl);
  http.addHeader("Content-Type", "application/x-www-form-urlencoded");
  
  String postData = "api_key=" + String(apiKey) + 
                    "&level=" + String(waterLevel) + 
                    "&location=Main Reservoir";
  
  int httpCode = http.POST(postData);
  Serial.println("Response: " + String(httpCode));
  http.end();
  
  delay(30000); // Wait 30 seconds
}
```

## Testing with cURL

You can test the API endpoint using cURL:

```bash
curl -X POST http://localhost:8000/api/water-level/submit/ \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "arduino_secret_key_2024",
    "level": 75.5,
    "location": "Main Reservoir",
    "notes": "Test reading"
  }'
```

## Testing with Python

```python
import requests
import json

url = "http://localhost:8000/api/water-level/submit/"
data = {
    "api_key": "arduino_secret_key_2024",
    "level": 75.5,
    "location": "Main Reservoir",
    "notes": "Test reading from Python"
}

response = requests.post(url, json=data)
print(response.json())
```

## Important Notes

1. **Network Configuration**: Make sure your Django server is accessible from your Arduino device. You may need to:
   - Configure firewall rules
   - Use your computer's local IP address (not localhost)
   - Ensure both devices are on the same network

2. **Security**: 
   - Change the default API key in production
   - Consider using HTTPS in production
   - You may want to add IP whitelisting for additional security

3. **Sensor Calibration**: Adjust the sensor reading conversion based on your specific water level sensor specifications.

4. **Error Handling**: Add retry logic in your Arduino code to handle network failures gracefully.

## Troubleshooting

- **Connection Refused**: Check if Django server is running and accessible
- **401 Unauthorized**: Verify your API key matches the one in settings.py
- **400 Bad Request**: Check that the level value is between 0-100 and is a valid number
- **Timeout**: Ensure your Arduino and server are on the same network

