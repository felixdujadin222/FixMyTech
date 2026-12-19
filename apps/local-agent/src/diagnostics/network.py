"""Network diagnostic collector."""

import psutil
import socket
from typing import Any


async def collect_network() -> dict[str, Any]:
    """Collect network diagnostic information."""
    interfaces = {}
    for name, addrs in psutil.net_if_addrs().items():
        interfaces[name] = []
        for addr in addrs:
            interfaces[name].append({
                "family": str(addr.family),
                "address": addr.address,
                "netmask": addr.netmask,
                "broadcast": addr.broadcast,
            })

    # Network I/O counters
    io_counters = psutil.net_io_counters(pernic=True)
    io_stats = {}
    for name, stats in io_counters.items():
        io_stats[name] = {
            "bytes_sent": stats.bytes_sent,
            "bytes_recv": stats.bytes_recv,
            "packets_sent": stats.packets_sent,
            "packets_recv": stats.packets_recv,
            "errin": stats.errin,
            "errout": stats.errout,
            "dropin": stats.dropin,
            "dropout": stats.dropout,
        }

    # Try to get default gateway and DNS
    gateway = None
    dns_servers = []
    try:
        import wmi
        c = wmi.WMI()
        for nic in c.Win32_NetworkAdapterConfiguration(IPEnabled=True):
            if nic.DefaultIPGateway:
                gateway = nic.DefaultIPGateway[0]
            if nic.DNSServerSearchOrder:
                dns_servers.extend(nic.DNSServerSearchOrder)
    except Exception:
        pass

    return {
        "interfaces": interfaces,
        "io_counters": io_stats,
        "default_gateway": gateway,
        "dns_servers": dns_servers,
        "hostname": socket.gethostname(),
    }