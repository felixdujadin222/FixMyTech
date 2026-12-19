"""Main diagnostic collector orchestrating all individual collectors."""

import platform
import asyncio
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any

import psutil

from src.diagnostics.cpu import collect_cpu
from src.diagnostics.memory import collect_memory
from src.diagnostics.disk import collect_disk
from src.diagnostics.network import collect_network
from src.diagnostics.processes import collect_processes
from src.diagnostics.events import collect_windows_events


@dataclass
class DiagnosticData:
    """Complete diagnostic data snapshot."""
    cpu: dict[str, Any]
    memory: dict[str, Any]
    disk: dict[str, Any]
    network: dict[str, Any]
    processes: list[dict[str, Any]]
    windows_events: list[dict[str, Any]]
    timestamp: str
    hostname: str
    os_version: str


async def collect_all(settings: Any) -> DiagnosticData:
    """Collect all diagnostic data in parallel."""
    # Run all collectors concurrently
    cpu_task = asyncio.create_task(collect_cpu())
    memory_task = asyncio.create_task(collect_memory())
    disk_task = asyncio.create_task(collect_disk())
    network_task = asyncio.create_task(collect_network())
    processes_task = asyncio.create_task(collect_processes())
    events_task = asyncio.create_task(collect_windows_events())

    cpu = await cpu_task
    memory = await memory_task
    disk = await disk_task
    network = await network_task
    processes = await processes_task
    windows_events = await events_task

    return DiagnosticData(
        cpu=cpu,
        memory=memory,
        disk=disk,
        network=network,
        processes=processes,
        windows_events=windows_events,
        timestamp=datetime.utcnow().isoformat() + "Z",
        hostname=platform.node(),
        os_version=platform.version(),
    )