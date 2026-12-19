"""Memory diagnostic collector."""

import psutil
from typing import Any


async def collect_memory() -> dict[str, Any]:
    """Collect memory diagnostic information."""
    virtual_mem = psutil.virtual_memory()
    swap_mem = psutil.swap_memory()

    return {
        "total_bytes": virtual_mem.total,
        "available_bytes": virtual_mem.available,
        "used_bytes": virtual_mem.used,
        "free_bytes": virtual_mem.free,
        "usage_percent": virtual_mem.percent,
        "swap": {
            "total_bytes": swap_mem.total,
            "used_bytes": swap_mem.used,
            "free_bytes": swap_mem.free,
            "usage_percent": swap_mem.percent,
        },
    }