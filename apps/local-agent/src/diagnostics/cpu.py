"""CPU diagnostic collector."""

import psutil
from typing import Any


async def collect_cpu() -> dict[str, Any]:
    """Collect CPU diagnostic information."""
    # CPU usage over a short interval
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count_logical = psutil.cpu_count(logical=True)
    cpu_count_physical = psutil.cpu_count(logical=False)
    cpu_freq = psutil.cpu_freq()

    # Per-CPU usage
    per_cpu = psutil.cpu_percent(interval=0.1, percpu=True)

    # Load average (Unix-like, on Windows returns empty)
    try:
        load_avg = psutil.getloadavg()
    except AttributeError:
        load_avg = None

    # CPU times
    cpu_times = psutil.cpu_times()

    return {
        "usage_percent": cpu_percent,
        "count_logical": cpu_count_logical,
        "count_physical": cpu_count_physical,
        "frequency_mhz": cpu_freq.current if cpu_freq else None,
        "frequency_min_mhz": cpu_freq.min if cpu_freq else None,
        "frequency_max_mhz": cpu_freq.max if cpu_freq else None,
        "per_cpu_percent": per_cpu,
        "load_average": list(load_avg) if load_avg else None,
        "times": {
            "user": cpu_times.user,
            "system": cpu_times.system,
            "idle": cpu_times.idle,
            "interrupt": getattr(cpu_times, "interrupt", 0),
            "dpc": getattr(cpu_times, "dpc", 0),
        },
    }