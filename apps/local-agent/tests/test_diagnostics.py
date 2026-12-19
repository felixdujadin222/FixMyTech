"""Tests for diagnostic collection modules."""

import pytest
from src.diagnostics.collector import collect_all, DiagnosticData
from src.config import Settings


@pytest.mark.asyncio
async def test_collect_all_returns_structured_data():
    """Test that collect_all returns properly structured diagnostic data."""
    settings = Settings()
    data = await collect_all(settings)

    assert isinstance(data, DiagnosticData)
    assert data.cpu is not None
    assert "usage_percent" in data.cpu
    assert data.memory is not None
    assert "usage_percent" in data.memory
    assert data.disk is not None
    assert "partitions" in data.disk
    assert data.network is not None
    assert "interfaces" in data.network
    assert isinstance(data.processes, list)
    assert isinstance(data.windows_events, list)
    assert data.timestamp
    assert data.hostname
    assert data.os_version


@pytest.mark.asyncio
async def test_cpu_collector():
    """Test CPU collector returns expected fields."""
    from src.diagnostics.cpu import collect_cpu

    cpu = await collect_cpu()
    assert "usage_percent" in cpu
    assert "count_logical" in cpu
    assert "count_physical" in cpu
    assert "per_cpu_percent" in cpu
    assert isinstance(cpu["per_cpu_percent"], list)


@pytest.mark.asyncio
async def test_memory_collector():
    """Test memory collector returns expected fields."""
    from src.diagnostics.memory import collect_memory

    mem = await collect_memory()
    assert "total_bytes" in mem
    assert "available_bytes" in mem
    assert "used_bytes" in mem
    assert "usage_percent" in mem
    assert "swap" in mem


@pytest.mark.asyncio
async def test_disk_collector():
    """Test disk collector returns expected fields."""
    from src.diagnostics.disk import collect_disk

    disk = await collect_disk()
    assert "partitions" in disk
    assert isinstance(disk["partitions"], list)
    if disk["partitions"]:
        part = disk["partitions"][0]
        assert "device" in part
        assert "mountpoint" in part
        assert "usage_percent" in part


@pytest.mark.asyncio
async def test_network_collector():
    """Test network collector returns expected fields."""
    from src.diagnostics.network import collect_network

    net = await collect_network()
    assert "interfaces" in net
    assert "io_counters" in net
    assert "hostname" in net


@pytest.mark.asyncio
async def test_processes_collector():
    """Test processes collector returns list."""
    from src.diagnostics.processes import collect_processes

    processes = await collect_processes()
    assert isinstance(processes, list)
    if processes:
        proc = processes[0]
        assert "pid" in proc
        assert "name" in proc
        assert "cpu_percent" in proc


@pytest.mark.asyncio
async def test_events_collector():
    """Test events collector returns list (may be empty)."""
    from src.diagnostics.events import collect_windows_events

    events = await collect_windows_events()
    assert isinstance(events, list)