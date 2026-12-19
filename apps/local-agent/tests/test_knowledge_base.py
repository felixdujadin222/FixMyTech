"""Tests for knowledge base matching engine."""

import pytest
from src.knowledge_base.loader import load_knowledge_base
from src.knowledge_base.matcher import match_findings
from src.knowledge_base.models import AiFinding, FindingSeverity
from src.diagnostics.collector import DiagnosticData


def create_mock_diagnostics() -> DiagnosticData:
    """Create mock diagnostic data for testing."""
    return DiagnosticData(
        cpu={
            "usage_percent": 96.0,
            "count_logical": 8,
            "count_physical": 4,
            "frequency_mhz": 3000,
            "per_cpu_percent": [90, 95, 100, 85, 92, 88, 97, 94],
            "times": {"user": 1000, "system": 500, "idle": 100, "interrupt": 0, "dpc": 0},
        },
        memory={
            "total_bytes": 16 * 1024**3,
            "available_bytes": 1 * 1024**3,
            "used_bytes": 15 * 1024**3,
            "free_bytes": 500 * 1024**2,
            "usage_percent": 93.0,
            "swap": {"total_bytes": 8 * 1024**3, "used_bytes": 4 * 1024**3, "free_bytes": 4 * 1024**3, "usage_percent": 50.0},
        },
        disk={
            "partitions": [
                {"device": "C:", "mountpoint": "C:\\", "fstype": "NTFS", "total_bytes": 500 * 1024**3, "used_bytes": 480 * 1024**3, "free_bytes": 20 * 1024**3, "usage_percent": 96.0}
            ],
            "io_counters": {"read_count": 1000, "write_count": 2000, "read_bytes": 10**9, "write_bytes": 2*10**9, "read_time_ms": 100, "write_time_ms": 200},
        },
        network={
            "interfaces": {"Ethernet": [{"family": "AF_INET", "address": "192.168.1.100", "netmask": "255.255.255.0", "broadcast": "192.168.1.255"}]},
            "io_counters": {"Ethernet": {"bytes_sent": 10**8, "bytes_recv": 2*10**8, "packets_sent": 1000, "packets_recv": 2000, "errin": 0, "errout": 0, "dropin": 0, "dropout": 0}},
            "default_gateway": "192.168.1.1",
            "dns_servers": ["8.8.8.8", "8.8.4.4"],
            "hostname": "TEST-PC",
        },
        processes=[],
        windows_events=[],
        timestamp="2024-01-01T00:00:00Z",
        hostname="TEST-PC",
        os_version="10.0.19045",
    )


def test_load_knowledge_base():
    """Test loading knowledge base from JSON files."""
    kb = load_knowledge_base("./knowledge-base")

    assert "cpu-diagnostics" in kb
    assert "memory-diagnostics" in kb
    assert "disk-diagnostics" in kb
    assert "network-diagnostics" in kb
    assert "events-diagnostics" in kb

    # Check structure
    cpu_kb = kb["cpu-diagnostics"]
    assert "patterns" in cpu_kb
    assert len(cpu_kb["patterns"]) > 0


def test_matcher_finds_high_cpu():
    """Test matcher finds high CPU usage pattern."""
    diagnostics = create_mock_diagnostics()
    kb = load_knowledge_base("./knowledge-base")

    findings = match_findings(diagnostics, kb, "computer slow")

    # Should find critical CPU usage
    cpu_findings = [f for f in findings if f.category == "cpu"]
    assert len(cpu_findings) > 0

    critical_cpu = [f for f in cpu_findings if f.severity == FindingSeverity.CRITICAL]
    assert len(critical_cpu) > 0
    assert critical_cpu[0].id == "cpu-critical-cpu-usage"


def test_matcher_finds_high_memory():
    """Test matcher finds high memory usage pattern."""
    diagnostics = create_mock_diagnostics()
    kb = load_knowledge_base("./knowledge-base")

    findings = match_findings(diagnostics, kb, "computer slow")

    memory_findings = [f for f in findings if f.category == "memory"]
    assert len(memory_findings) > 0

    high_memory = [f for f in memory_findings if f.severity == FindingSeverity.HIGH]
    assert len(high_memory) > 0


def test_matcher_finds_low_disk():
    """Test matcher finds low disk space pattern."""
    diagnostics = create_mock_diagnostics()
    kb = load_knowledge_base("./knowledge-base")

    findings = match_findings(diagnostics, kb, "disk full")

    disk_findings = [f for f in findings if f.category == "disk"]
    assert len(disk_findings) > 0

    high_disk = [f for f in disk_findings if f.severity == FindingSeverity.HIGH]
    assert len(high_disk) > 0


def test_matcher_finds_no_dns():
    """Test matcher finds no DNS servers pattern."""
    diagnostics = create_mock_diagnostics()
    # Override DNS to empty
    diagnostics.network["dns_servers"] = []

    kb = load_knowledge_base("./knowledge-base")
    findings = match_findings(diagnostics, kb, "no internet")

    network_findings = [f for f in findings if f.category == "network"]
    dns_findings = [f for f in network_findings if "dns" in f.id.lower()]
    assert len(dns_findings) > 0


def test_findings_sorted_by_severity():
    """Test findings are sorted by severity and confidence."""
    diagnostics = create_mock_diagnostics()
    kb = load_knowledge_base("./knowledge-base")

    findings = match_findings(diagnostics, kb, "test")

    # Critical should come before high, high before medium, etc.
    severity_order = {FindingSeverity.CRITICAL: 0, FindingSeverity.HIGH: 1,
                      FindingSeverity.MEDIUM: 2, FindingSeverity.LOW: 3}

    for i in range(len(findings) - 1):
        curr_sev = severity_order.get(findings[i].severity, 4)
        next_sev = severity_order.get(findings[i+1].severity, 4)
        assert curr_sev <= next_sev, "Findings not sorted by severity"


def test_finding_structure():
    """Test finding has all required fields."""
    diagnostics = create_mock_diagnostics()
    kb = load_knowledge_base("./knowledge-base")

    findings = match_findings(diagnostics, kb, "test")

    for finding in findings:
        assert isinstance(finding, AiFinding)
        assert finding.id
        assert finding.title
        assert finding.description
        assert finding.severity in FindingSeverity
        assert finding.category
        assert isinstance(finding.evidence, dict)
        assert isinstance(finding.suggested_actions, list)
        assert 0.0 <= finding.confidence <= 1.0
        assert finding.knowledge_base_ref