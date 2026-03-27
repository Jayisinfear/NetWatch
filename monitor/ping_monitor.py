"""
ping_monitor.py
---------------
Uses the OS-native ping command to measure ICMP round-trip time (RTT)
and detect packet loss for a given host.
Covers CN concepts: ICMP protocol, RTT, packet loss, network reachability.
"""

import subprocess
import platform
import re
import time


def ping_host(host: str) -> dict:
    """
    Ping a host once and return latency / reachability info.

    Returns:
        dict with keys: host, alive, latency_ms, timestamp
    """
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", "2000", host]
    else:
        cmd = ["ping", "-c", "1", "-W", "2", host]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5
        )
        output = result.stdout + result.stderr
        alive = result.returncode == 0
        latency = _parse_latency(output, system)

        return {
            "host": host,
            "alive": alive,
            "latency_ms": latency,
            "timestamp": time.time()
        }
    except subprocess.TimeoutExpired:
        return {"host": host, "alive": False, "latency_ms": None, "timestamp": time.time()}
    except Exception as e:
        return {"host": host, "alive": False, "latency_ms": None, "timestamp": time.time(), "error": str(e)}


def _parse_latency(output: str, system: str) -> float | None:
    """Parse RTT from ping output (platform-specific)."""
    if system == "windows":
        # "Average = 14ms" or "Minimum = 14ms, Maximum = 14ms, Average = 14ms"
        match = re.search(r"Average\s*=\s*(\d+)ms", output)
        if match:
            return float(match.group(1))
        # Sometimes shows "time<1ms" for very fast pings
        match = re.search(r"time[<=](\d+)ms", output)
        if match:
            return float(match.group(1))
        if re.search(r"time<1ms", output):
            return 0.5
    else:
        # "rtt min/avg/max/mdev = 1.234/2.345/3.456/0.100 ms"
        match = re.search(r"rtt .+?= [\d.]+/([\d.]+)", output)
        if match:
            return float(match.group(1))
        # Alternative: "time=2.34 ms"
        match = re.search(r"time=([\d.]+)\s*ms", output)
        if match:
            return float(match.group(1))
    return None


def ping_multiple(hosts: list[str]) -> list[dict]:
    """Ping a list of hosts sequentially and return results."""
    return [ping_host(h) for h in hosts]
