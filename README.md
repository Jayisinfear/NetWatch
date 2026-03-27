# 🌐 NetWatch — Network Monitoring System

> **Computer Networks (CN) Subject Project**  
> A real-time network monitoring dashboard built with Python Flask, Socket.IO, and Chart.js

![Dashboard Preview](https://img.shields.io/badge/Status-Live-brightgreen?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-black?style=for-the-badge&logo=flask)
![License](https://img.shields.io/badge/License-MIT-purple?style=for-the-badge)

---

## 📌 Table of Contents

- [About the Project](#about-the-project)
- [Features](#features)
- [CN Concepts Covered](#cn-concepts-covered)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [How to Run](#how-to-run)
- [REST API Reference](#rest-api-reference)
- [Screenshots](#screenshots)
- [How It Works](#how-it-works)
- [Team / Author](#team--author)

---

## 📖 About the Project

**NetWatch** is a full-stack Network Monitoring System developed as a project for the **Computer Networks (CN)** subject. It provides a real-time web dashboard that allows users to:

- Monitor live **bandwidth usage** of network interfaces
- **Ping multiple hosts** continuously and track latency (RTT) and packet loss
- Perform **TCP port scans** to detect open services on any host
- **Discover active devices** on the local network using a ping sweep
- View **network interface statistics** (bytes, packets, errors)
- Receive **automatic alerts** when hosts go down or latency spikes

All data is pushed to the browser in real time using **WebSocket (Socket.IO)** — no manual page refresh needed.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📊 **Live Bandwidth Chart** | Real-time download & upload speed graph (KB/s), updates every 2 seconds |
| 📶 **Ping Latency Chart** | Multi-host RTT (Round Trip Time) chart with 30-point history |
| 📡 **Host Status Monitor** | Live status grid showing each host's reachability and latency |
| 🎯 **Manage Monitored Hosts** | Dynamically add or remove hosts to monitor at runtime |
| 🔌 **Network Interface Stats** | View bytes sent/received, packet counts, and error counts per NIC |
| 🔍 **TCP Port Scanner** | Threaded TCP connect scanner with well-known service detection |
| 🌐 **Host Discovery (Ping Sweep)** | Scan entire /24 subnet to find all live devices |
| 🏓 **Quick Ping Tool** | One-click ping any host with latency history bar chart |
| ⚠️ **Alert System** | Automatic alerts when hosts are unreachable or latency > 300ms |
| 🔄 **Real-Time WebSocket** | Socket.IO WebSocket pushes all updates live to the browser |

---

## 📚 CN Concepts Covered

This project demonstrates the following Computer Networks concepts:

| Concept | Where Used |
|---|---|
| **ICMP Protocol** | Ping monitor uses OS-level ICMP echo requests |
| **Round Trip Time (RTT)** | Measured and displayed per host on the latency chart |
| **Packet Loss** | Detected when ping returns non-zero exit code |
| **TCP 3-Way Handshake** | Port scanner uses TCP connect to verify open ports |
| **Well-Known Port Numbers** | 50+ port-to-service mappings (HTTP=80, SSH=22, etc.) |
| **Network Throughput / Bandwidth** | Measured in KB/s using psutil net_io_counters |
| **Network Interfaces (NIC)** | Listed with IP, bytes, packets, and error statistics |
| **IP Addressing & Subnetting** | Auto-detects local subnet (e.g. 192.168.1.0/24) |
| **Host Reachability** | Ping sweep across all IPs in a subnet |
| **WebSocket Protocol** | Socket.IO full-duplex channel for real-time data push |

---

## 🛠️ Tech Stack

### Backend
| Tool | Purpose |
|---|---|
| **Python 3.10+** | Core programming language |
| **Flask 3.0** | Web framework & REST API |
| **Flask-SocketIO** | WebSocket server for real-time push |
| **Eventlet** | Async I/O for concurrent WebSocket connections |
| **psutil** | Cross-platform network interface statistics |
| **subprocess** | OS-native ping command execution |
| **socket** | TCP port scanning |
| **threading / ThreadPoolExecutor** | Parallel port scanning and host discovery |

### Frontend
| Tool | Purpose |
|---|---|
| **HTML5 / CSS3** | Dashboard structure and styling |
| **Vanilla JavaScript** | UI logic and API calls |
| **Chart.js 4** | Live bandwidth and latency charts |
| **Socket.IO Client** | WebSocket client for real-time updates |
| **Google Fonts (Inter + JetBrains Mono)** | Typography |

---

## 📁 Project Structure

```
network-monitor/
│
├── app.py                    # Main Flask app, SocketIO server, REST API, background monitor
│
├── requirements.txt          # Python dependencies
│
├── monitor/                  # Monitoring modules (backend logic)
│   ├── __init__.py
│   ├── ping_monitor.py       # ICMP ping using OS subprocess
│   ├── port_scanner.py       # Threaded TCP connect port scanner
│   ├── bandwidth.py          # Network throughput via psutil
│   └── host_discovery.py     # Subnet ping sweep host discovery
│
├── templates/
│   └── index.html            # Main dashboard HTML (Jinja2 template)
│
└── static/
    ├── css/
    │   └── style.css         # Dark glassmorphism dashboard styles
    └── js/
        └── app.js            # Socket.IO client + Chart.js logic
```

---

## ⚙️ Installation

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)
- Internet connection (for pinging external hosts)

### Step 1: Clone or Download the Project
```bash
# If using Git
git clone <your-repo-url>
cd network-monitor

# OR simply navigate to the project folder
cd C:\Users\Jay\.gemini\antigravity\scratch\network-monitor
```

### Step 2: Install Dependencies
```powershell
pip install -r requirements.txt
```

This installs:
- `flask` — Web framework
- `flask-socketio` — WebSocket server
- `psutil` — Network stats
- `eventlet` — Async IO

---

## ▶️ How to Run

```powershell
python app.py
```

Then open your browser and go to:

```
http://localhost:5000
```

The dashboard will automatically:
1. Connect via WebSocket (green "Connected" badge appears)
2. Start pinging the pre-configured hosts every 2 seconds
3. Plot live bandwidth and latency charts
4. Show your local IP and subnet in the header

### Default Monitored Hosts
| Host | Service |
|---|---|
| `8.8.8.8` | Google DNS |
| `1.1.1.1` | Cloudflare DNS |
| `google.com` | Google |
| `github.com` | GitHub |

You can add or remove hosts through the dashboard's **Manage Hosts** tab.

---

## 🌐 REST API Reference

The backend exposes the following REST API endpoints:

| Method | Endpoint | Description | Body / Params |
|---|---|---|---|
| `GET` | `/` | Serves the dashboard | — |
| `GET` | `/api/interfaces` | List all network interfaces with stats | — |
| `GET` | `/api/ping` | Ping a single host | `?host=8.8.8.8` |
| `POST` | `/api/scan` | TCP port scan a host | `{"host": "127.0.0.1", "ports": "80,443,22"}` |
| `POST` | `/api/discover` | Discover hosts on subnet | `{"subnet": "192.168.1.0/24"}` |
| `POST` | `/api/add_host` | Add host to monitor | `{"host": "yahoo.com"}` |
| `POST` | `/api/remove_host` | Remove monitored host | `{"host": "yahoo.com"}` |
| `GET` | `/api/monitored` | List all monitored hosts | — |
| `GET` | `/api/alerts` | Get recent alerts | — |

### WebSocket Events (Socket.IO)

| Event | Direction | Payload |
|---|---|---|
| `connect` | Client → Server | Triggers initial data push |
| `bandwidth_update` | Server → Client | `{current: {...}, history: {...}}` |
| `ping_update` | Server → Client | `{results: [...], history: {...}}` |
| `alert_update` | Server → Client | `{alerts: [...]}` |

---

## 📸 Screenshots

### Live Dashboard
The dashboard shows real-time bandwidth, ping latency for all monitored hosts, and their status.

### Features Demonstrated
- **Header**: Shows hostname, local IP, subnet, live clock, and WebSocket connection status
- **Stat Cards**: Hosts Up, Avg Latency, Download Speed, Upload Speed
- **Charts**: Live bandwidth line chart + per-host ping latency chart
- **Host Status Grid**: Individual ping status cards per host
- **Port Scanner**: Enter any host, scan for open TCP ports
- **Host Discovery**: One-click subnet sweep to find all devices
- **Alert Log**: Auto-generated alerts for network anomalies

---

## 🔍 How It Works

### Architecture

```
Browser (Dashboard)
      ↕ WebSocket (Socket.IO)
      ↕ HTTP REST API
  Flask Server (app.py)
      |
      ├── Background Thread (every 2 sec)
      │       ├── ping_monitor.py  → pings all monitored hosts
      │       └── bandwidth.py     → reads net_io_counters
      │
      ├── /api/scan  → port_scanner.py (ThreadPoolExecutor TCP connect)
      └── /api/discover → host_discovery.py (parallel ping sweep)
```

### Ping Monitor Flow
1. Background thread runs every 2 seconds
2. For each host: runs `ping -n 1 <host>` (Windows) or `ping -c 1 <host>` (Linux)
3. Parses RTT from output using regex
4. If host is down → generates alert
5. If latency > 300ms → generates warning alert
6. Results pushed to browser via `ping_update` WebSocket event

### Port Scanner Flow
1. User submits host + optional port list
2. `ThreadPoolExecutor` spawns up to 50 parallel threads
3. Each thread attempts `socket.connect_ex(host, port)`
4. Returns open/closed/filtered state + service name from lookup table
5. Results rendered as table in the dashboard

### Bandwidth Monitor Flow
1. Reads `psutil.net_io_counters()` every 2 seconds
2. Computes delta bytes since last reading
3. Divides by elapsed time → bytes/sec → converted to KB/s
4. History arrays trimmed to last 30 points
5. Pushed to browser via `bandwidth_update` WebSocket event

---

## 👤 Team / Author

| Name | Roll No. | Subject |
|---|---|---|
| *(Your Name)* | *(Your Roll No.)* | Computer Networks (CN) |

> **Project**: Network Monitoring System  
> **Language**: Python + JavaScript  
> **Framework**: Flask + Socket.IO + Chart.js  

---

## 📄 License

This project is developed for academic purposes as part of the Computer Networks (CN) subject.

---

*Built with Python 🐍, Flask 🌶️, and Socket.IO ⚡*
