"""
bandwidth.py
------------
Monitors network interface throughput using psutil.
Covers CN concepts: bandwidth, throughput, network interfaces, data rate.
"""

import psutil
import time


_prev_counters = {}
_prev_time = {}


def get_all_interfaces() -> list[dict]:
    """Return stats for all active network interfaces."""
    counters = psutil.net_io_counters(pernic=True)
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    interfaces = []
    for name, ioc in counters.items():
        st = stats.get(name)
        if st and not st.isup:
            continue  # skip down interfaces

        addr_list = addrs.get(name, [])
        ipv4 = next((a.address for a in addr_list if a.family.name in ("AF_INET", "2")), "N/A")

        interfaces.append({
            "name": name,
            "ipv4": ipv4,
            "bytes_sent": ioc.bytes_sent,
            "bytes_recv": ioc.bytes_recv,
            "packets_sent": ioc.packets_sent,
            "packets_recv": ioc.packets_recv,
            "errin": ioc.errin,
            "errout": ioc.errout,
            "dropin": ioc.dropin,
            "dropout": ioc.dropout,
            "speed_mbps": st.speed if st else 0,
        })
    return interfaces


def get_throughput(interface: str = None) -> dict:
    """
    Calculate real-time throughput (bytes/sec) for an interface (or totals).
    Call this repeatedly; first call provides baseline, subsequent calls give delta.
    """
    global _prev_counters, _prev_time

    if interface:
        counters = psutil.net_io_counters(pernic=True)
        ioc = counters.get(interface)
        if not ioc:
            return {"error": f"Interface {interface} not found"}
        key = interface
        sent = ioc.bytes_sent
        recv = ioc.bytes_recv
    else:
        ioc = psutil.net_io_counters()
        key = "__total__"
        sent = ioc.bytes_sent
        recv = ioc.bytes_recv

    now = time.time()

    if key not in _prev_counters:
        _prev_counters[key] = (sent, recv)
        _prev_time[key] = now
        return {
            "interface": key,
            "upload_bps": 0,
            "download_bps": 0,
            "upload_mbps": 0.0,
            "download_mbps": 0.0,
            "timestamp": now
        }

    prev_sent, prev_recv = _prev_counters[key]
    elapsed = now - _prev_time[key]
    if elapsed == 0:
        elapsed = 0.001

    upload_bps = max(0, (sent - prev_sent) / elapsed)
    download_bps = max(0, (recv - prev_recv) / elapsed)

    _prev_counters[key] = (sent, recv)
    _prev_time[key] = now

    return {
        "interface": key,
        "upload_bps": upload_bps,
        "download_bps": download_bps,
        "upload_kbps": round(upload_bps / 1024, 2),
        "download_kbps": round(download_bps / 1024, 2),
        "upload_mbps": round(upload_bps / (1024 * 1024), 4),
        "download_mbps": round(download_bps / (1024 * 1024), 4),
        "timestamp": now
    }


def format_bytes(num_bytes: float) -> str:
    """Human-readable bytes string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} PB"
