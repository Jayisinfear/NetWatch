"""
app.py — Network Monitoring System
====================================
Flask + SocketIO server that:
  - Serves the dashboard UI
  - Exposes REST endpoints for ping, port scan, host discovery
  - Pushes real-time bandwidth & ping stats via WebSocket every 2 seconds
"""

import time
import threading
import socket

import eventlet
eventlet.monkey_patch()

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit

from monitor.ping_monitor import ping_host, ping_multiple
from monitor.port_scanner import scan_host
from monitor.bandwidth import get_throughput, get_all_interfaces, format_bytes
from monitor.host_discovery import discover_hosts, get_local_subnet

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = "cn-network-monitor-2024"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# ---------------------------------------------------------------------------
# State shared between background thread and request handlers
# ---------------------------------------------------------------------------
MONITORED_HOSTS = [
    "8.8.8.8",        # Google DNS
    "1.1.1.1",        # Cloudflare DNS
    "google.com",     # Google
    "github.com",     # GitHub
]

alerts = []          # list of alert dicts
ping_history = {}    # host -> list of latencies (last 30)
bw_history = {       # bandwidth history lists (last 30 points)
    "upload": [],
    "download": [],
    "timestamps": []
}

HISTORY_LEN = 30    # keep last 30 data points

# ---------------------------------------------------------------------------
# Background monitoring loop
# ---------------------------------------------------------------------------

def monitoring_loop():
    """Background thread: every 2 seconds emit bandwidth + ping updates."""
    global ping_history, bw_history, alerts

    while True:
        try:
            # --- Bandwidth ---
            bw = get_throughput()
            bw_history["upload"].append(round(bw.get("upload_kbps", 0), 2))
            bw_history["download"].append(round(bw.get("download_kbps", 0), 2))
            bw_history["timestamps"].append(time.strftime("%H:%M:%S"))
            # Trim to last HISTORY_LEN
            for key in bw_history:
                if len(bw_history[key]) > HISTORY_LEN:
                    bw_history[key] = bw_history[key][-HISTORY_LEN:]

            # --- Ping all monitored hosts ---
            ping_results = []
            hosts_snapshot = list(MONITORED_HOSTS)  # avoid mutation during iteration
            for host in hosts_snapshot:
                res = ping_host(host)
                ping_results.append(res)

                # Keep history per host
                if host not in ping_history:
                    ping_history[host] = []
                latency = res["latency_ms"] if res["alive"] else None
                ping_history[host].append(latency)
                if len(ping_history[host]) > HISTORY_LEN:
                    ping_history[host] = ping_history[host][-HISTORY_LEN:]

                # Alert if host is down or latency > 300ms
                if not res["alive"]:
                    alert = {
                        "type": "danger",
                        "icon": "[!]",
                        "message": f"Host {host} is UNREACHABLE",
                        "time": time.strftime("%H:%M:%S")
                    }
                    alerts.insert(0, alert)
                    alerts = alerts[:50]
                elif res["latency_ms"] and res["latency_ms"] > 300:
                    alert = {
                        "type": "warning",
                        "icon": "[~]",
                        "message": f"High latency on {host}: {res['latency_ms']}ms",
                        "time": time.strftime("%H:%M:%S")
                    }
                    alerts.insert(0, alert)
                    alerts = alerts[:50]

            # --- Emit to all connected clients ---
            socketio.emit("bandwidth_update", {
                "current": bw,
                "history": bw_history
            })
            socketio.emit("ping_update", {
                "results": ping_results,
                "history": ping_history
            })
            socketio.emit("alert_update", {"alerts": alerts[:20]})

        except Exception as ex:
            print(f"[Monitor] Error in loop: {ex}")

        eventlet.sleep(2)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    local_subnet, local_ip = get_local_subnet()
    return render_template("index.html",
                           local_ip=local_ip or "Unknown",
                           local_subnet=local_subnet or "Unknown",
                           hostname=socket.gethostname())


@app.route("/api/interfaces")
def api_interfaces():
    """GET all network interfaces with stats."""
    ifaces = get_all_interfaces()
    for iface in ifaces:
        iface["bytes_sent_fmt"] = format_bytes(iface["bytes_sent"])
        iface["bytes_recv_fmt"] = format_bytes(iface["bytes_recv"])
    return jsonify({"interfaces": ifaces})


@app.route("/api/ping")
def api_ping():
    """GET ?host=<hostname>  — ping a single host."""
    host = request.args.get("host", "").strip()
    if not host:
        return jsonify({"error": "Missing host parameter"}), 400
    result = ping_host(host)
    return jsonify(result)


@app.route("/api/scan", methods=["POST"])
def api_scan():
    """POST {host, ports} — TCP port scan."""
    data = request.get_json(silent=True) or {}
    host = data.get("host", "127.0.0.1").strip()
    ports_raw = data.get("ports", None)

    if ports_raw:
        try:
            if isinstance(ports_raw, str):
                ports = [int(p.strip()) for p in ports_raw.split(",") if p.strip()]
            else:
                ports = [int(p) for p in ports_raw]
        except ValueError:
            return jsonify({"error": "Invalid ports list"}), 400
    else:
        ports = None

    result = scan_host(host, ports)
    return jsonify(result)


@app.route("/api/discover", methods=["POST"])
def api_discover():
    """POST {subnet?} — discover hosts on subnet."""
    data = request.get_json(silent=True) or {}
    subnet = data.get("subnet", None)
    result = discover_hosts(subnet)
    return jsonify(result)


@app.route("/api/add_host", methods=["POST"])
def api_add_host():
    """POST {host} — add a host to the monitored list."""
    global MONITORED_HOSTS
    data = request.get_json(silent=True) or {}
    host = data.get("host", "").strip()
    if not host:
        return jsonify({"error": "Missing host"}), 400
    if host not in MONITORED_HOSTS:
        MONITORED_HOSTS.append(host)
    return jsonify({"monitored": MONITORED_HOSTS})


@app.route("/api/remove_host", methods=["POST"])
def api_remove_host():
    """POST {host} — remove a host from the monitored list."""
    global MONITORED_HOSTS
    data = request.get_json(silent=True) or {}
    host = data.get("host", "").strip()
    if host in MONITORED_HOSTS:
        MONITORED_HOSTS.remove(host)
        if host in ping_history:
            del ping_history[host]
    return jsonify({"monitored": MONITORED_HOSTS})


@app.route("/api/monitored")
def api_monitored():
    return jsonify({"hosts": MONITORED_HOSTS})


@app.route("/api/alerts")
def api_alerts():
    return jsonify({"alerts": alerts[:20]})


# ---------------------------------------------------------------------------
# SocketIO events
# ---------------------------------------------------------------------------

@socketio.on("connect")
def on_connect():
    print(f"[WS] Client connected: {request.sid}")
    # Send initial state immediately
    emit("bandwidth_update", {"current": get_throughput(), "history": bw_history})
    emit("alert_update", {"alerts": alerts[:20]})


@socketio.on("disconnect")
def on_disconnect():
    print(f"[WS] Client disconnected: {request.sid}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 55)
    print("  [NET] Network Monitoring System -- CN Project")
    print("=" * 55)
    print("  Dashboard : http://localhost:5000")
    print("=" * 55)

    # Start background monitoring thread
    t = threading.Thread(target=monitoring_loop, daemon=True)
    t.start()

    socketio.run(app, host="0.0.0.0", port=5000, debug=False)
