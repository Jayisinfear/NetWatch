"""
host_discovery.py
-----------------
Discovers active hosts on the local subnet using TCP/socket probing.
Covers CN concepts: subnetting, IP addressing, ARP-like discovery, host reachability.
"""

import socket
import platform
import subprocess
import ipaddress
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def get_local_subnet() -> str | None:
    """Auto-detect the local machine's primary subnet (e.g. 192.168.1.0/24)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        # Assume /24 subnet
        parts = local_ip.split(".")
        subnet = f"{parts[0]}.{parts[1]}.{parts[2]}.0/24"
        return subnet, local_ip
    except Exception:
        return None, None


def ping_check(ip: str) -> bool:
    """Fast ping check (single packet, short timeout)."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", "500", str(ip)]
    else:
        cmd = ["ping", "-c", "1", "-W", "1", str(ip)]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=3)
        return result.returncode == 0
    except Exception:
        return False


def resolve_hostname(ip: str) -> str:
    """Try reverse DNS lookup."""
    try:
        return socket.gethostbyaddr(str(ip))[0]
    except Exception:
        return ""


def discover_hosts(subnet: str = None, max_workers: int = 50) -> dict:
    """
    Scan a subnet range and return list of live hosts.
    subnet: CIDR string like '192.168.1.0/24'. Auto-detect if None.
    """
    auto_subnet, local_ip = get_local_subnet()
    if subnet is None:
        subnet = auto_subnet

    if subnet is None:
        return {"error": "Could not determine subnet", "hosts": []}

    try:
        network = ipaddress.IPv4Network(subnet, strict=False)
    except ValueError as e:
        return {"error": str(e), "hosts": []}

    hosts_to_scan = list(network.hosts())
    # Limit to /24 max to avoid massive scans
    if len(hosts_to_scan) > 254:
        hosts_to_scan = hosts_to_scan[:254]

    live_hosts = []
    start = time.time()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(ping_check, ip): ip for ip in hosts_to_scan}
        for future in as_completed(futures):
            ip = futures[future]
            if future.result():
                hostname = resolve_hostname(str(ip))
                is_local = (str(ip) == local_ip)
                live_hosts.append({
                    "ip": str(ip),
                    "hostname": hostname or str(ip),
                    "is_local": is_local,
                    "status": "up"
                })

    live_hosts.sort(key=lambda x: [int(p) for p in x["ip"].split(".")])
    elapsed = round(time.time() - start, 2)

    return {
        "subnet": subnet,
        "local_ip": local_ip,
        "total_scanned": len(hosts_to_scan),
        "live_count": len(live_hosts),
        "elapsed_sec": elapsed,
        "hosts": live_hosts,
        "timestamp": time.time()
    }
