# AERAS Implementation Guide
## Complete Setup & Deployment Instructions

**Version**: 1.0.0  
**Date**: November 2025  
**Target**: Developers, System Administrators, Hackathon Judges

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start Guide](#quick-start-guide)
3. [Development Environment Setup](#development-environment-setup)
4. [Hardware Setup (ESP32 IoT Block)](#hardware-setup-esp32-iot-block)
5. [Backend Installation](#backend-installation)
6. [Database Configuration](#database-configuration)
7. [Running the Application](#running-the-application)
8. [Testing & Validation](#testing--validation)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)

---

## 1. Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| **Python** | 3.10+ (3.12 recommended) | Backend runtime |
| **pip** | Latest | Package manager |
| **Git** | Latest | Version control |
| **Arduino IDE** | 2.0+ | ESP32 programming |
| **VS Code** | Latest | Code editor (optional) |
| **PostgreSQL** | 14+ | Production database |
| **Redis** | 6+ | Caching (production) |

### Hardware Requirements

**For User IoT Block**:
- ESP32-WROOM-32 development board
- HC-SR04 ultrasonic sensor
- LDR (Light Dependent Resistor) module
- 2× LEDs (Yellow, Green)
- 2× 220Ω resistors
- Push button (tactile switch)
- Breadboard or PCB
- Jumper wires
- 5V power supply (2A minimum)

**For Development Machine**:
- Windows 10/11, macOS 11+, or Linux (Ubuntu 20.04+)
- 8GB RAM minimum (16GB recommended)
- 10GB free disk space
- Internet connection for package installation

### Required Knowledge

- **Basic**: Python basics, command line usage
- **Intermediate**: Flask framework, SQL databases
- **Advanced**: ESP32 programming (Arduino/MicroPython), WebSocket communication

---

## 2. Quick Start Guide

### 5-Minute Setup (Development)

For those familiar with Python development who just want to run the system:

```bash
# 1. Clone and navigate
git clone https://github.com/your-org/aeras.git
cd aeras

# 2. Create virtual environment
python -m venv.venv
# Windows PowerShell:.venv\Scripts\Activate.ps1
# macOS/Linux:
source.venv/bin/activate

# 3. Install dependencies
cd section_b/backend
pip install -r requirements.txt

# 4. Initialize database
python seed_data.py

# 5. Run backend server
python app.py

# Server will start at http://localhost:5000
```

Open browser: `http://localhost:5000/dashboard`

### Test with Simulator

```bash
# In a new terminal (keep backend running)
cd section_b/iot_simulator
python simulator.py

# Follow on-screen menu to simulate rides
```

---

## 3. Development Environment Setup

### Windows Setup

#### Step 1: Install Python

1. Download Python 3.12 from [python.org](https://www.python.org/downloads/)
2. Run installer
3. **Important**: Check "Add Python to PATH"
4. Click "Install Now"
5. Verify installation:

```powershell
python --version
# Should output: Python 3.12.x

pip --version
# Should output: pip 24.x.x
```

#### Step 2: Install Git

1. Download from [git-scm.com](https://git-scm.com/download/win)
2. Run installer with default options
3. Verify:

```powershell
git --version
# Should output: git version 2.x.x
```

#### Step 3: Install VS Code (Optional but Recommended)

1. Download from [code.visualstudio.com](https://code.visualstudio.com/)
2. Install with default options
3. Recommended extensions:
   - Python (Microsoft)
   - Pylance (Microsoft)
   - SQLite Viewer
   - REST Client

### macOS Setup

```bash
# Install Homebrew (if not installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3.12
brew install python@3.12

# Install Git
brew install git

# Verify
python3.12 --version
git --version
```

### Linux (Ubuntu/Debian) Setup

```bash
# Update package list
sudo apt update && sudo apt upgrade -y

# Install Python 3.12
sudo apt install python3.12 python3.12-venv python3-pip -y

# Install Git
sudo apt install git -y

# Install build essentials (for some pip packages)
sudo apt install build-essential python3.12-dev -y

# Verify
python3.12 --version
git --version
```

---

## 4. Hardware Setup (ESP32 IoT Block)

### Circuit Diagram

```
ESP32 Pin Connections:
┌────────────────────────────────────────┐
│                                        │
│  HC-SR04 Ultrasonic Sensor            │
│  ├── VCC → 5V                          │
│  ├── GND → GND                         │
│  ├── TRIG → GPIO 5                     │
│  └── ECHO → GPIO 18                    │
│                                        │
│  LDR Module                            │
│  ├── VCC → 3.3V                        │
│  ├── GND → GND                         │
│  └── OUT → GPIO 34 (ADC)               │
│                                        │
│  Push Button                           │
│  ├── One leg → GPIO 15                 │
│  └── Other leg → GND                   │
│  (Internal pull-up enabled)            │
│                                        │
│  Yellow LED                            │
│  ├── Anode (+) → GPIO 2                │
│  └── Cathode (-) → 220Ω → GND         │
│                                        │
│  Green LED                             │
│  ├── Anode (+) → GPIO 4                │
│  └── Cathode (-) → 220Ω → GND         │
│                                        │
│  Power                                 │
│  ├── 5V → Vin                          │
│  └── GND → GND                         │
│                                        │
└────────────────────────────────────────┘
```

### Physical Assembly

#### Step 1: Prepare Components

1. **Test LEDs**:
   ```
   Connect LED → 220Ω resistor → 3.3V (briefly)
   Both LEDs should light up
   ```

2. **Test Ultrasonic Sensor**:
   ```
   Connect VCC to 5V, GND to GND
   Sensor should have power LED on
   ```

3. **Test Button**:
   ```
   Use multimeter in continuity mode
   Should beep when pressed
   ```

#### Step 2: Breadboard Layout

```
Breadboard Layout (Top View):
═══════════════════════════════════════════

Power Rails:
[+] ← 5V from ESP32
[-] ← GND from ESP32

Components:
Row 1-5:    HC-SR04 sensor
Row 7-10:   LDR module
Row 12-13:  Push button
Row 15:     Yellow LED + resistor
Row 17:     Green LED + resistor
Row 20-30:  ESP32 (straddling center gap)

═══════════════════════════════════════════
```

#### Step 3: Wiring Connections

**Critical**: Double-check all connections before powering on!

1. **Connect Power Rails**:
   ```
   ESP32 Vin → Breadboard positive rail (+)
   ESP32 GND → Breadboard negative rail (-)
   ```

2. **HC-SR04 Sensor**:
   ```
   VCC → (+) rail
   GND → (-) rail
   TRIG → ESP32 GPIO 5
   ECHO → ESP32 GPIO 18
   ```

3. **LDR Module**:
   ```
   VCC → ESP32 3.3V pin
   GND → (-) rail
   OUT → ESP32 GPIO 34
   ```

4. **Push Button**:
   ```
   One leg → ESP32 GPIO 15
   Other leg → (-) rail
   ```

5. **Yellow LED**:
   ```
   Long leg (anode) → GPIO 2
   Short leg (cathode) → 220Ω resistor → (-) rail
   ```

6. **Green LED**:
   ```
   Long leg (anode) → GPIO 4
   Short leg (cathode) → 220Ω resistor → (-) rail
   ```

### Programming ESP32

#### Step 1: Install Arduino IDE

1. Download from [arduino.cc](https://www.arduino.cc/en/software)
2. Install with default options

#### Step 2: Add ESP32 Board Support

1. Open Arduino IDE
2. Go to **File → Preferences**
3. In "Additional Board Manager URLs", add:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
4. Click **OK**
5. Go to **Tools → Board → Board Manager**
6. Search "ESP32"
7. Install "**esp32** by Espressif Systems" (version 2.0.0+)

#### Step 3: Install Required Libraries

1. Go to **Sketch → Include Library → Manage Libraries**
2. Install these libraries:
   - **WiFi** (built-in with ESP32)
   - **HTTPClient** (built-in)
   - **WebSocketsClient** by Markus Sattler
   - **ArduinoJson** by Benoit Blanchon (v6+)

#### Step 4: Configure Board

1. Connect ESP32 to computer via USB
2. Go to **Tools** menu:
   - **Board**: "ESP32 Dev Module"
   - **Upload Speed**: 921600
   - **Flash Frequency**: 80MHz
   - **Flash Mode**: QIO
   - **Flash Size**: 4MB
   - **Port**: Select your ESP32 port (e.g., COM3 on Windows)

#### Step 5: Upload Code

1. Create new sketch: **File → New**
2. Copy ESP32 code from `section_a/user_block/user_block.ino` (or create):

```cpp
#include <WiFi.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>

// Wi-Fi credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Backend server
const char* serverHost = "192.168.1.100";  // Replace with your computer's IP
const int serverPort = 5000;

// Pin definitions
#define TRIG_PIN 5
#define ECHO_PIN 18
#define LDR_PIN 34
#define BUTTON_PIN 15
#define YELLOW_LED 2
#define GREEN_LED 4

// User configuration
const int USER_ID = 1;
const int PICKUP_LOCATION_ID = 1;
const int DROPOFF_LOCATION_ID = 2;

// WebSocket client
WebSocketsClient webSocket;

// State variables
enum State {
  IDLE,
  RIDE_REQUESTED,
  RIDE_ACCEPTED,
  RIDE_IN_PROGRESS
};

State currentState = IDLE;
int currentRideId = -1;
unsigned long lastDetectionTime = 0;
bool userDetected = false;

void setup() {
  Serial.begin(115200);
  
  // Configure pins
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(LDR_PIN, INPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  
  // Turn off LEDs initially
  digitalWrite(YELLOW_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  
  // Connect to Wi-Fi
  connectWiFi();
  
  // Connect to WebSocket
  webSocket.begin(serverHost, serverPort, "/socket.io/?EIO=4&transport=websocket");
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000);
  
  Serial.println("User Block Ready!");
}

void loop() {
  webSocket.loop();
  
  // Check ultrasonic sensor
  checkUserPresence();
  
  // Check button press (destination confirmation)
  if (currentState == RIDE_IN_PROGRESS && digitalRead(BUTTON_PIN) == LOW) {
    delay(50);  // Debounce
    if (digitalRead(BUTTON_PIN) == LOW) {
      Serial.println("Destination reached (button pressed)");
      // Could send completion notification if needed
      delay(1000);
    }
  }
  
  // Check LDR for laser frequency
  checkLaserFrequency();
  
  delay(100);
}

void connectWiFi() {
  Serial.print("Connecting to WiFi");
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status()!= WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println(" Connected!");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println(" Failed!");
    // Restart ESP32 if can't connect
    ESP.restart();
  }
}

void checkUserPresence() {
  long distance = getDistance();
  
  if (distance > 0 && distance < 800) {  // Within 8 meters
    if (!userDetected) {
      userDetected = true;
      lastDetectionTime = millis();
      Serial.println("User detected at " + String(distance) + " cm");
      
      // If idle, request ride after 2 seconds of continuous detection
      if (currentState == IDLE && (millis() - lastDetectionTime > 2000)) {
        requestRide();
      }
    }
  } else {
    userDetected = false;
  }
}

long getDistance() {
  // Send trigger pulse
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  
  // Read echo pulse
  long duration = pulseIn(ECHO_PIN, HIGH, 30000);  // 30ms timeout
  
  if (duration == 0) {
    return -1;  // No echo
  }
  
  // Calculate distance in cm
  long distance = duration * 0.034 / 2;
  return distance;
}

void checkLaserFrequency() {
  int ldrValue = analogRead(LDR_PIN);
  
  // Check if laser is detected (frequency-based logic can be added)
  if (ldrValue > 2000) {  // Threshold for laser detection
    Serial.println("Privilege laser detected: " + String(ldrValue));
  }
}

void requestRide() {
  if (WiFi.status()!= WL_CONNECTED) {
    Serial.println("WiFi not connected!");
    return;
  }
  
  HTTPClient http;
  String url = String("http://") + serverHost + ":" + serverPort + "/api/ride/request";
  
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  
  // Create JSON payload
  StaticJsonDocument<200> doc;
  doc["user_id"] = USER_ID;
  doc["pickup_location_id"] = PICKUP_LOCATION_ID;
  doc["dropoff_location_id"] = DROPOFF_LOCATION_ID;
  
  String requestBody;
  serializeJson(doc, requestBody);
  
  Serial.println("Requesting ride...");
  int httpCode = http.POST(requestBody);
  
  if (httpCode == 201) {
    String response = http.getString();
    Serial.println("Ride requested successfully!");
    
    // Parse response to get ride_id
    StaticJsonDocument<300> responseDoc;
    deserializeJson(responseDoc, response);
    currentRideId = responseDoc["ride_id"];
    
    currentState = RIDE_REQUESTED;
    
    // Register WebSocket for this user
    registerWebSocket();
  } else {
    Serial.println("Ride request failed: " + String(httpCode));
  }
  
  http.end();
}

void registerWebSocket() {
  StaticJsonDocument<200> doc;
  doc["user_id"] = USER_ID;
  
  String payload;
  serializeJson(doc, payload);
  
  // Send registration event
  String socketPayload = String("42[\"register_user\",") + payload + "]";
  webSocket.sendTXT(socketPayload);
  
  Serial.println("Registered for WebSocket notifications");
}

void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
  switch(type) {
    case WStype_DISCONNECTED:
      Serial.println("WebSocket disconnected");
      break;
      
    case WStype_CONNECTED:
      Serial.println("WebSocket connected");
      registerWebSocket();
      break;
      
    case WStype_TEXT:
      handleWebSocketMessage((char*)payload, length);
      break;
  }
}

void handleWebSocketMessage(char* payload, size_t length) {
  Serial.println("WebSocket message: " + String(payload));
  
  // Parse Socket.IO format: 42["event_name", {...}]
  String message = String(payload);
  
  if (message.indexOf("ride_accepted") > 0) {
    Serial.println("Ride accepted by puller!");
    digitalWrite(YELLOW_LED, HIGH);  // Turn on Yellow LED
    currentState = RIDE_ACCEPTED;
  }
  else if (message.indexOf("pickup_confirmed") > 0) {
    Serial.println("Puller confirmed pickup!");
    digitalWrite(YELLOW_LED, LOW);   // Turn off Yellow LED
    digitalWrite(GREEN_LED, HIGH);   // Turn on Green LED
    currentState = RIDE_IN_PROGRESS;
  }
  else if (message.indexOf("ride_completed") > 0) {
    Serial.println("Ride completed!");
    digitalWrite(GREEN_LED, LOW);    // Turn off Green LED
    currentState = IDLE;
    currentRideId = -1;
  }
}
```

3. **Update Configuration**:
   - Replace `YOUR_WIFI_SSID` with your Wi-Fi name
   - Replace `YOUR_WIFI_PASSWORD` with your Wi-Fi password
   - Replace `192.168.1.100` with your computer's IP address

   **Find your computer's IP**:
   ```powershell
   # Windows
   ipconfig
   # Look for "IPv4 Address" under your active network
   
   # macOS/Linux
   ifconfig
   # Look for "inet" address
   ```

4. **Upload to ESP32**:
   - Click **Upload** button (→)
   - Wait for "Done uploading" message
   - Open **Serial Monitor** (Tools → Serial Monitor)
   - Set baud rate to **115200**
   - You should see connection messages

---

## 5. Backend Installation

### Step 1: Clone Repository

```bash
# Clone from GitHub
git clone https://github.com/your-org/aeras.git
cd aeras

# Or if you have the files locally, navigate to folder
cd C:\Users\WindowsRocks\Documents\iotrix
```

### Step 2: Create Virtual Environment

**Windows (PowerShell)**:
```powershell
# Create virtual environment
python -m venv.venv

# Activate (PowerShell).venv\Scripts\Activate.ps1

# If you get execution policy error:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**macOS/Linux**:
```bash
# Create virtual environment
python3.12 -m venv.venv

# Activate
source.venv/bin/activate
```

You should see `(.venv)` at the beginning of your prompt.

### Step 3: Install Dependencies

```bash
# Navigate to backend folder
cd section_b/backend

# Upgrade pip
python -m pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# Verify installation
pip list
```

Expected packages (20+ packages):
- Flask 3.0.0
- Flask-SocketIO 5.3.5
- Flask-CORS 4.0.0
- SQLAlchemy 2.0.23
- python-socketio 5.10.0
- python-engineio 4.8.0
- (and dependencies)

---

## 6. Database Configuration

### Development (SQLite - Default)

SQLite is used by default and requires no configuration.

```bash
# Initialize database
cd section_b/backend
python seed_data.py

# Output should show:
# ✅ Database created successfully
# ✅ Seeded 5 users
# ✅ Seeded 10 pullers
# ✅ Seeded 8 locations
```

Database file location: `section_b/backend/aeras.db`

### View Database Contents

**Using SQLite Browser** (Recommended):
1. Download [DB Browser for SQLite](https://sqlitebrowser.org/)
2. Open `aeras.db` file
3. Browse tables: users, pullers, rides, locations, points_history

**Using Command Line**:
```bash
sqlite3 aeras.db

# SQLite commands:.tables                    # List all tables.schema users              # Show users table schema
SELECT * FROM users;       # Query users
SELECT * FROM pullers WHERE is_online = 1;  # Online pullers.quit                      # Exit
```

### Production (PostgreSQL)

For production deployment, switch to PostgreSQL:

#### Step 1: Install PostgreSQL

**Windows**:
- Download from [postgresql.org](https://www.postgresql.org/download/windows/)
- Run installer
- Remember the password for `postgres` user

**macOS**:
```bash
brew install postgresql@14
brew services start postgresql@14
```

**Linux**:
```bash
sudo apt install postgresql postgresql-contrib -y
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### Step 2: Create Database

```bash
# Switch to postgres user
sudo -u postgres psql

# In PostgreSQL prompt:
CREATE DATABASE aeras;
CREATE USER aeras_user WITH PASSWORD 'secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE aeras TO aeras_user;
\q
```

#### Step 3: Update Configuration

Edit `section_b/backend/app.py`:

```python
# Change this line:
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///aeras.db')

# To:
DATABASE_URL = 'postgresql://aeras_user:secure_password_here@localhost/aeras'
```

#### Step 4: Install PostgreSQL Adapter

```bash
pip install psycopg2-binary
```

#### Step 5: Run Migrations

```bash
python seed_data.py
```

---

## 7. Running the Application

### Start Backend Server

```bash
# Make sure virtual environment is activated
# (.venv should appear in prompt)

# Navigate to backend directory
cd section_b/backend

# Run Flask application
python app.py

# Expected output:
# * Running on http://0.0.0.0:5000
# * Restarting with stat
# * Debugger is active!
```

Server is now running! Keep this terminal open.

### Access Admin Dashboard

1. Open web browser
2. Navigate to: `http://localhost:5000/dashboard`
3. You should see the admin dashboard with:
   - Real-time ride statistics
   - Active rides table
   - Pullers status
   - System health

### Test with IoT Simulator

In a **new terminal** (keep backend running):

```bash
# Activate virtual environment
# Windows:.venv\Scripts\Activate.ps1
# macOS/Linux:
source.venv/bin/activate

# Navigate to simulator
cd section_b/iot_simulator

# Run simulator
python simulator.py
```

**Simulator Menu**:
```
========================================
   AERAS IoT Block Simulator
========================================

1. Request a Ride
2. View Pending Rides
3. Accept Ride (as Puller)
4. Confirm Pickup
5. Complete Ride
6. View Puller Stats
7. Toggle Puller Online Status
8. Update Puller Location
9. Exit

Enter your choice (1-9):
```

**Test Flow**:
1. Choose **7** → Toggle puller #1 online
2. Choose **1** → Request ride for user #1
3. Watch admin dashboard → Ride appears as "PENDING"
4. Choose **3** → Accept ride as puller #1
5. Watch dashboard → Ride status changes to "ACCEPTED"
6. Choose **4** → Confirm pickup
7. Choose **5** → Complete ride (enter GPS coordinates)
8. Choose **6** → View puller points

---

## 8. Testing & Validation

### Run Integration Tests

```bash
# Navigate to integration tests
cd section_c/integration_tests

# Run all tests
pytest -v

# Run specific test file
pytest test_end_to_end_journey.py -v

# Run with detailed output
pytest -v -s

# Expected output:
# test_complete_ride_journey PASSED
# test_multiple_pullers_race_condition PASSED
#... (18 tests total)
# ==================== 18 passed in 5.23s ====================
```

### Run Edge Case Tests

```bash
cd section_c/integration_tests
pytest test_edge_cases.py -v

# Tests for:
# - Missing GPS data
# - Network failures
# - Database errors
# - Concurrent requests
# - Invalid input data
```

### Test Coverage Report

```bash
# Install coverage tool
pip install pytest-cov

# Run with coverage
pytest --cov=section_b/backend --cov-report=html

# Open coverage report
# Windows:
start htmlcov/index.html
# macOS:
open htmlcov/index.html
# Linux:
xdg-open htmlcov/index.html
```

### Manual Testing Checklist

- [ ] Backend server starts without errors
- [ ] Admin dashboard loads and shows real-time data
- [ ] Can create ride request (simulator or API)
- [ ] Nearest pullers receive WebSocket notification
- [ ] Puller can accept ride (first-accept-wins works)
- [ ] User block (ESP32) LEDs change correctly:
  - [ ] Yellow LED turns on when ride accepted
  - [ ] Green LED turns on when pickup confirmed
  - [ ] LEDs turn off after ride completes
- [ ] GPS points calculated correctly (<10m = 10 points)
- [ ] Puller points updated in database
- [ ] Admin dashboard updates in real-time
- [ ] Multiple simultaneous rides work correctly

---

## 9. Production Deployment

### Cloud Platform Options

#### Option 1: Heroku (Easiest)

```bash
# Install Heroku CLI
# Windows: Download from heroku.com
# macOS: brew install heroku/brew/heroku
# Linux: curl https://cli-assets.heroku.com/install.sh | sh

# Login
heroku login

# Create app
heroku create aeras-backend

# Add PostgreSQL addon
heroku addons:create heroku-postgresql:hobby-dev

# Deploy
git push heroku main

# Run migrations
heroku run python seed_data.py

# Open app
heroku open
```

#### Option 2: AWS EC2

**Launch Instance**:
1. Go to AWS Console → EC2
2. Launch Ubuntu 22.04 instance (t2.medium)
3. Configure security groups:
   - Port 22 (SSH)
   - Port 80 (HTTP)
   - Port 443 (HTTPS)
4. Create/download key pair

**Deploy Application**:
```bash
# SSH into instance
ssh -i "your-key.pem" ubuntu@your-ec2-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install python3.12 python3.12-venv python3-pip nginx postgresql redis-server -y

# Clone repository
git clone https://github.com/your-org/aeras.git
cd aeras

# Setup (follow steps 5-7 from Development Environment)
python3.12 -m venv.venv
source.venv/bin/activate
cd section_b/backend
pip install -r requirements.txt
pip install gunicorn gevent psycopg2-binary

# Configure PostgreSQL (follow Section 6)
# Setup Nginx (see Technical Documentation)
# Create systemd service (see Technical Documentation)

# Start services
sudo systemctl start aeras
sudo systemctl start nginx
```

#### Option 3: DigitalOcean (App Platform)

1. Go to DigitalOcean Console
2. Create → App
3. Connect GitHub repository
4. Configure:
   - Build Command: `pip install -r section_b/backend/requirements.txt`
   - Run Command: `gunicorn -w 4 -b 0.0.0.0:8080 section_b.backend.app:app`
5. Add PostgreSQL database addon
6. Deploy

### Domain & SSL Setup

#### Get Free Domain (for testing)
- Use subdomain from: Freenom, No-IP, DuckDNS
- Or use: `your-app.herokuapp.com`, `your-app.ondigital ocean.app`

#### SSL Certificate (Free)
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Get certificate
sudo certbot --nginx -d api.yourdomain.com

# Auto-renewal
sudo certbot renew --dry-run
```

---

## 10. Troubleshooting

### Common Issues & Solutions

#### Issue 1: "Module not found" Error

**Symptoms**:
```
ModuleNotFoundError: No module named 'flask'
```

**Solution**:
```bash
# Ensure virtual environment is activated
# Windows:.venv\Scripts\Activate.ps1
# macOS/Linux:
source.venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

#### Issue 2: Port 5000 Already in Use

**Symptoms**:
```
OSError: [Errno 48] Address already in use
```

**Solution**:
```bash
# Windows (PowerShell):
Get-Process -Id (Get-NetTCPConnection -LocalPort 5000).OwningProcess | Stop-Process

# macOS/Linux:
lsof -ti:5000 | xargs kill -9

# Or change port in app.py:
socketio.run(app, host='0.0.0.0', port=5001, debug=True)
```

#### Issue 3: ESP32 Won't Connect to WiFi

**Symptoms**:
```
WiFi connection failed
```

**Solutions**:
1. **Check credentials**: Ensure SSID and password are correct
2. **Signal strength**: Move ESP32 closer to router
3. **2.4GHz network**: ESP32 doesn't support 5GHz WiFi
4. **Static IP**: Try assigning static IP:
   ```cpp
   IPAddress local_IP(192, 168, 1, 50);
   IPAddress gateway(192, 168, 1, 1);
   IPAddress subnet(255, 255, 255, 0);
   WiFi.config(local_IP, gateway, subnet);
   WiFi.begin(ssid, password);
   ```

#### Issue 4: WebSocket Not Connecting

**Symptoms**:
- ESP32 connects to WiFi but no WebSocket messages
- Dashboard doesn't update in real-time

**Solutions**:
1. **Check server IP**: Ensure ESP32 has correct backend IP
2. **Firewall**: Allow port 5000 in firewall
   ```bash
   # Windows:
   netsh advfirewall firewall add rule name="AERAS Backend" dir=in action=allow protocol=TCP localport=5000
   ```
3. **CORS**: Check Flask-CORS is installed and configured
4. **Check logs**: Look at backend terminal for connection attempts

#### Issue 5: Database Locked Error (SQLite)

**Symptoms**:
```
sqlite3.OperationalError: database is locked
```

**Solutions**:
1. **Close other connections**: Close DB Browser, other scripts
2. **Increase timeout**:
   ```python
   engine = create_engine('sqlite:///aeras.db', 
                          connect_args={'timeout': 30})
   ```
3. **Use PostgreSQL**: For production with multiple connections

#### Issue 6: GPS Points Not Calculating

**Symptoms**:
- Ride completes but puller gets 0 points
- `point_status` is "PENDING" or "ERROR"

**Solutions**:
1. **Check GPS coordinates**: Must be valid lat/lon
   ```python
   # Valid example:
   dropoff_latitude = 22.4725
   dropoff_longitude = 91.9845
   ```
2. **Check point_management.py**: Ensure function is being called
3. **Database logs**: Check `points_history` table for error messages
4. **Admin review**: Use admin dashboard to manually adjust points

#### Issue 7: LEDs Not Working

**Symptoms**:
- ESP32 works but LEDs don't light up

**Solutions**:
1. **Check polarity**: Long leg = anode (+), short leg = cathode (-)
2. **Test LEDs**: Connect directly to 3.3V (with resistor)
3. **Check GPIO pins**: Use multimeter to check voltage
4. **Resistor value**: Should be 220Ω (Red-Red-Brown)
5. **Brightness**: If too dim, reduce resistor to 150Ω

#### Issue 8: Ultrasonic Sensor Timeout

**Symptoms**:
```
Distance: -1 cm (no echo received)
```

**Solutions**:
1. **Obstruction**: Ensure clear line of sight (no objects blocking)
2. **Distance**: Object should be 2cm - 400cm away
3. **Angle**: Sensor works in 15° cone (point directly at target)
4. **Power**: Ensure stable 5V supply (not 3.3V)
5. **Wiring**: Check TRIG and ECHO are not swapped

#### Issue 9: High Memory Usage

**Symptoms**:
- Backend becomes slow over time
- System runs out of memory

**Solutions**:
1. **Database connections**: Ensure sessions are closed
   ```python
   try:
       # database operations
   finally:
       db.session.close()
   ```
2. **WebSocket connections**: Limit max connections
3. **Logging**: Rotate log files, limit size
4. **Upgrade server**: Use more RAM (16GB recommended)

#### Issue 10: Test Failures

**Symptoms**:
```
FAILED test_end_to_end_journey.py::test_complete_ride_journey
```

**Solutions**:
1. **Database state**: Reset database before tests
   ```bash
   rm section_b/backend/aeras.db
   python section_b/backend/seed_data.py
   pytest
   ```
2. **Server running**: Stop backend server before running tests
3. **Dependencies**: Ensure pytest and pytest-cov installed
4. **Isolation**: Run tests one by one to identify issue
   ```bash
   pytest test_end_to_end_journey.py::test_complete_ride_journey -v
   ```

### Getting Help

#### Debug Mode

Enable detailed logging:

```python
# In app.py, change:
app.config['DEBUG'] = True

# Add logging:
import logging
logging.basicConfig(level=logging.DEBUG)
```

#### Check Logs

**Backend logs**:
```bash
# In terminal running Flask app, look for errors

# Or redirect to file:
python app.py > backend.log 2>&1
```

**ESP32 logs**:
- Open Serial Monitor in Arduino IDE
- Set baud rate to 115200
- Watch for connection/error messages

#### System Information

Collect system info for support:

```bash
# Python version
python --version

# Installed packages
pip list

# System info (Windows)
systeminfo

# System info (macOS/Linux)
uname -a
df -h
free -h
```

### Support Resources

- **Documentation**: All files in `section_d/`
- **Code Examples**: `section_b/iot_simulator/simulator.py`
- **Tests**: `section_c/integration_tests/`
- **GitHub Issues**: (repository URL)
- **Email Support**: support@aeras.com

---

## Appendix: Configuration Templates

### A..env File Template

Create `.env` file in `section_b/backend/`:

```bash
# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production

# Database
DATABASE_URL=sqlite:///aeras.db
# Production:
# DATABASE_URL=postgresql://user:password@localhost/aeras

# Redis (optional)
REDIS_URL=redis://localhost:6379/0

# Server
HOST=0.0.0.0
PORT=5000

# CORS
CORS_ORIGINS=*
# Production:
# CORS_ORIGINS=https://yourdomain.com

# WebSocket
WEBSOCKET_PING_INTERVAL=25
WEBSOCKET_PING_TIMEOUT=60

# Monitoring
ENABLE_HEALTH_CHECKS=True
HEALTH_CHECK_INTERVAL=60

# Points System
BASE_POINTS_PER_RIDE=10
POINTS_EXPIRE_DAYS=30
```

### B. requirements.txt (Complete)

```txt
Flask==3.0.0
Flask-SocketIO==5.3.5
Flask-CORS==4.0.0
python-socketio==5.10.0
python-engineio==4.8.0
SQLAlchemy==2.0.23
Werkzeug==3.0.1
gevent==23.9.1
gevent-websocket==0.10.1
redis==5.0.1
pytest==7.4.3
pytest-cov==4.1.0
requests==2.31.0
gunicorn==21.2.0
psycopg2-binary==2.9.9  # For PostgreSQL
```

---

## Conclusion

You now have a complete implementation guide for the AERAS system! Follow these steps sequentially:

1. ✅ **Setup environment** (Python, Git, Arduino IDE)
2. ✅ **Assemble hardware** (ESP32 + sensors + LEDs)
3. ✅ **Install backend** (Virtual environment + dependencies)
4. ✅ **Configure database** (SQLite for dev, PostgreSQL for prod)
5. ✅ **Run application** (Backend server + admin dashboard)
6. ✅ **Test system** (Integration tests + manual testing)
7. ✅ **Deploy** (Choose cloud platform)
8. ✅ **Monitor & maintain** (Logs, health checks)

For any issues, refer to the Troubleshooting section or check other documentation files.

---

*AERAS Implementation Guide v1.0*  
*Section D: Setup & Deployment*  
*November 2025*
