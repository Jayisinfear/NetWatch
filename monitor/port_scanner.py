"""
port_scanner.py
---------------
TCP connect scanner: attempts to establish a TCP connection to each port.
Covers CN concepts: TCP 3-way handshake, well-known ports, socket programming.
"""

import socket
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# Well-known port → service name mapping
COMMON_SERVICES = {
    20:   "FTP-Data",
    21:   "FTP",
    22:   "SSH",
    23:   "Telnet",
    25:   "SMTP",
    53:   "DNS",
    67:   "DHCP-Server",
    68:   "DHCP-Client",
    69:   "TFTP",
    80:   "HTTP",
    110:  "POP3",
    119:  "NNTP",
    123:  "NTP",
    135:  "MS-RPC",
    137:  "NetBIOS-NS",
    139:  "NetBIOS-SSN",
    143:  "IMAP",
    161:  "SNMP",
    194:  "IRC",
    389:  "LDAP",
    443:  "HTTPS",
    445:  "SMB",
    465:  "SMTPS",
    514:  "Syslog",
    587:  "SMTP-Submission",
    631:  "IPP",
    636:  "LDAPS",
    873:  "rsync",
    993:  "IMAPS",
    995:  "POP3S",
    1080: "SOCKS",
    1194: "OpenVPN",
    1433: "MSSQL",
    1723: "PPTP",
    1900: "UPnP",
    2082: "cPanel",
    2083: "cPanel-SSL",
    2375: "Docker",
    2376: "Docker-SSL",
    3000: "Node/Dev",
    3306: "MySQL",
    3389: "RDP",
    4369: "Erlang",
    5000: "Flask/Dev",
    5432: "PostgreSQL",
    5672: "RabbitMQ",
    5900: "VNC",
    6379: "Redis",
    6443: "Kubernetes",
    7070: "RTSP",
    8000: "HTTP-Alt",
    8080: "HTTP-Proxy",
    8443: "HTTPS-Alt",
    8888: "Jupyter",
    9200: "Elasticsearch",
    9300: "Elasticsearch-Cluster",
    27017: "MongoDB",
    27018: "MongoDB-Shard",
}

DEFAULT_PORTS = sorted(COMMON_SERVICES.keys())


def scan_port(host: str, port: int, timeout: float = 1.0) -> dict:
    """
    Attempt a TCP connect to host:port.
    Returns dict with port, state, service.
    """
    service = COMMON_SERVICES.get(port, "Unknown")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            result = s.connect_ex((host, port))
            if result == 0:
                # Try to grab banner
                banner = ""
                try:
                    s.settimeout(0.5)
                    banner = s.recv(256).decode("utf-8", errors="ignore").strip()
                except Exception:
                    pass
                return {"port": port, "state": "open", "service": service, "banner": banner}
            else:
                return {"port": port, "state": "closed", "service": service, "banner": ""}
    except socket.timeout:
        return {"port": port, "state": "filtered", "service": service, "banner": ""}
    except Exception as e:
        return {"port": port, "state": "error", "service": service, "banner": str(e)}


def scan_host(host: str, ports: list[int] = None, max_workers: int = 50) -> dict:
    """
    Scan a host for open ports using a thread pool.
    Returns summary dict with open ports list.
    """
    if ports is None:
        ports = DEFAULT_PORTS

    start = time.time()
    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(scan_port, host, p): p for p in ports}
        for future in as_completed(futures):
            results.append(future.result())

    elapsed = round(time.time() - start, 2)
    open_ports = sorted([r for r in results if r["state"] == "open"], key=lambda x: x["port"])

    return {
        "host": host,
        "total_scanned": len(ports),
        "open_count": len(open_ports),
        "elapsed_sec": elapsed,
        "open_ports": open_ports,
        "all_results": sorted(results, key=lambda x: x["port"]),
        "timestamp": time.time()
    }
