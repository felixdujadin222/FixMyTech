"""Windows Events diagnostic collector."""

from typing import Any
from datetime import datetime, timedelta


async def collect_windows_events() -> list[dict[str, Any]]:
    """Collect recent Windows system events (errors/warnings from last 24 hours)."""
    events = []

    try:
        import wmi
        c = wmi.WMI()

        # Query for error and warning events from System log in last 24 hours
        cutoff = datetime.utcnow() - timedelta(hours=24)
        cutoff_str = cutoff.strftime("%Y%m%d%H%M%S.%f")[:-3] + "Z"

        query = (
            f"SELECT TimeGenerated, EventCode, EventType, SourceName, Message "
            f"FROM Win32_NTLogEvent "
            f"WHERE Logfile='System' AND (EventType=1 OR EventType=2) "
            f"AND TimeGenerated >= '{cutoff_str}'"
        )

        for event in c.query(query):
            events.append({
                "timestamp": event.TimeGenerated,
                "event_id": event.EventCode,
                "level": "error" if event.EventType == 1 else "warning",
                "source": event.SourceName,
                "message": event.Message[:500] if event.Message else "",  # Truncate long messages
            })

            if len(events) >= 100:  # Limit to 100 events
                break

    except Exception:
        # WMI not available or query failed
        pass

    return events