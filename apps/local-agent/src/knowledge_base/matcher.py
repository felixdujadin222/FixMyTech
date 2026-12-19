"""Knowledge base pattern matcher."""

from typing import Any
from dataclasses import asdict

from src.knowledge_base.models import AiFinding, FindingSeverity, KnowledgeBasePattern
from src.diagnostics.collector import DiagnosticData


def _evaluate_condition(data: dict, condition: dict) -> bool:
    """Evaluate a condition against diagnostic data.

    Condition format: {"cpu.usage_percent": {">": 80}}
    Supports operators: >, <, >=, <=, ==, !=, in, not_in
    Supports wildcards: "disk.partitions.*.usage_percent" matches any partition
    """
    for path, operator_value in condition.items():
        # Navigate to the value in data, supporting wildcards
        values = _get_values_at_path(data, path)

        if not values:
            return False

        # All values must match the condition
        for value in values:
            match = False
            for op, expected in operator_value.items():
                if op == ">":
                    if value > expected:
                        match = True
                elif op == "<":
                    if value < expected:
                        match = True
                elif op == ">=":
                    if value >= expected:
                        match = True
                elif op == "<=":
                    if value <= expected:
                        match = True
                elif op == "==":
                    if value == expected:
                        match = True
                elif op == "!=":
                    if value != expected:
                        match = True
                elif op == "in":
                    if value in expected:
                        match = True
                elif op == "not_in":
                    if value not in expected:
                        match = True
                else:
                    return False
            if not match:
                return False

    return True


def _get_values_at_path(data: dict, path: str) -> list:
    """Get values at a path, supporting wildcards (*)."""
    keys = path.split(".")
    return _traverse_with_wildcard(data, keys, 0)


def _traverse_with_wildcard(data: Any, keys: list, index: int) -> list:
    """Recursively traverse data with wildcard support."""
    if index >= len(keys):
        return [data] if data is not None else []

    key = keys[index]

    if key == "*":
        # Wildcard: iterate over all items in list or dict
        results = []
        if isinstance(data, list):
            for item in data:
                results.extend(_traverse_with_wildcard(item, keys, index + 1))
        elif isinstance(data, dict):
            for item in data.values():
                results.extend(_traverse_with_wildcard(item, keys, index + 1))
        return results
    else:
        # Regular key
        if isinstance(data, dict) and key in data:
            return _traverse_with_wildcard(data[key], keys, index + 1)
        elif isinstance(data, list) and key.isdigit():
            idx = int(key)
            if 0 <= idx < len(data):
                return _traverse_with_wildcard(data[idx], keys, index + 1)
        return []


def _create_finding(pattern: KnowledgeBasePattern, diagnostics: DiagnosticData, evidence: dict) -> AiFinding:
    """Create an AiFinding from a matched pattern."""
    return AiFinding(
        id=f"{pattern.category}-{pattern.id}",
        title=pattern.title,
        description=pattern.description,
        severity=pattern.severity,
        category=pattern.category,
        evidence=evidence,
        suggested_actions=pattern.suggested_actions,
        confidence=pattern.confidence,
        knowledge_base_ref=pattern.id,
    )


def match_findings(
    diagnostics: DiagnosticData,
    kb: dict[str, Any],
    problem_description: str
) -> list[AiFinding]:
    """Match diagnostic data against knowledge base patterns."""
    findings = []

    # Convert diagnostics to dict for easier access
    diag_dict = {
        "cpu": diagnostics.cpu,
        "memory": diagnostics.memory,
        "disk": diagnostics.disk,
        "network": diagnostics.network,
        "processes": diagnostics.processes,
        "windows_events": diagnostics.windows_events,
    }

    # Iterate through knowledge base categories
    for category_name, category_data in kb.items():
        patterns = category_data.get("patterns", [])

        for pattern_data in patterns:
            try:
                pattern = KnowledgeBasePattern(**pattern_data)

                # Check if pattern condition matches
                if _evaluate_condition(diag_dict, pattern.condition):
                    # Build evidence dict
                    evidence = {}
                    for path in pattern.condition.keys():
                        keys = path.split(".")
                        value = diag_dict
                        for key in keys:
                            if isinstance(value, dict) and key in value:
                                value = value[key]
                            else:
                                value = None
                                break
                        evidence[path] = value

                    finding = _create_finding(pattern, diagnostics, evidence)
                    findings.append(finding)

            except Exception:
                # Skip malformed patterns
                continue

    # Sort by severity and confidence
    severity_order = {FindingSeverity.CRITICAL: 0, FindingSeverity.HIGH: 1,
                      FindingSeverity.MEDIUM: 2, FindingSeverity.LOW: 3}
    findings.sort(key=lambda f: (severity_order.get(f.severity, 4), -f.confidence))

    return findings