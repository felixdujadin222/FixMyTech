"""Processes diagnostic collector."""

import psutil
from typing import Any


async def collect_processes() -> list[dict[str, Any]]:
    """Collect top processes by CPU and memory usage."""
    processes = []

    for proc in psutil.process_iter([
        "pid", "name", "username", "cpu_percent", "memory_percent",
        "memory_info", "status", "create_time", "num_threads"
    ]):
        try:
            info = proc.info
            if info["cpu_percent"] is not None and info["cpu_percent"] > 0.1:
                processes.append({
                    "pid": info["pid"],
                    "name": info["name"],
                    "username": info["username"],
                    "cpu_percent": info["cpu_percent"],
                    "memory_percent": info["memory_percent"],
                    "memory_rss_bytes": info["memory_info"].rss if info["memory_info"] else 0,
                    "memory_vms_bytes": info["memory_info"].vms if info["memory_info"] else 0,
                    "status": info["status"],
                    "create_time": info["create_time"],
                    "num_threads": info["num_threads"],
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # Sort by CPU usage descending and take top 50
    processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
    return processes[:50]