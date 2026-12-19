"""Disk diagnostic collector."""

import psutil
import platform
from typing import Any


async def collect_disk() -> dict[str, Any]:
    """Collect disk diagnostic information."""
    partitions = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            partitions.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total_bytes": usage.total,
                "used_bytes": usage.used,
                "free_bytes": usage.free,
                "usage_percent": (usage.used / usage.total * 100) if usage.total > 0 else 0,
            })
        except PermissionError:
            # Skip partitions we can't access
            continue
        except OSError:
            continue

    # Disk I/O counters
    io_counters = psutil.disk_io_counters()

    return {
        "partitions": partitions,
        "io_counters": {
            "read_count": io_counters.read_count if io_counters else 0,
            "write_count": io_counters.write_count if io_counters else 0,
            "read_bytes": io_counters.read_bytes if io_counters else 0,
            "write_bytes": io_counters.write_bytes if io_counters else 0,
            "read_time_ms": io_counters.read_time if io_counters else 0,
            "write_time_ms": io_counters.write_time if io_counters else 0,
        } if io_counters else None,
    }