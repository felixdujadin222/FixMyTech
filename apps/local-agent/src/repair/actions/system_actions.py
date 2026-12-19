"""System repair action implementations."""

import asyncio
import subprocess
import tempfile
import os
import shutil
from datetime import datetime
from typing import Awaitable

from src.protocol import RepairAction, RepairActionResult


async def _run_command(cmd: list[str], timeout: int = 60) -> tuple[int, str, str]:
    """Run a command and return (exit_code, stdout, stderr)."""
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")
    except asyncio.TimeoutError:
        return -1, "", f"Command timed out after {timeout}s"
    except Exception as e:
        return -1, "", str(e)


async def _run_powershell(script: str, timeout: int = 60) -> tuple[int, str, str]:
    """Run a PowerShell script and return (exit_code, stdout, stderr)."""
    return await _run_command(["powershell", "-NoProfile", "-Command", script], timeout)


# --- Action Handlers ---

async def handle_restart_service(action: RepairAction) -> RepairActionResult:
    """Restart a Windows service."""
    start_time = datetime.utcnow()
    service_name = action.description.split(" ")[-1] if " " in action.description else action.description

    # Try to stop then start the service
    code, stdout, stderr = await _run_powershell(f"Restart-Service -Name '{service_name}' -Force -ErrorAction Stop")

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output=f"Service '{service_name}' restarted successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to restart service: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_flush_dns_cache(action: RepairAction) -> RepairActionResult:
    """Flush DNS cache."""
    start_time = datetime.utcnow()

    code, stdout, stderr = await _run_command(["ipconfig", "/flushdns"])

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="DNS cache flushed successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to flush DNS: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_clear_temp_files(action: RepairAction) -> RepairActionResult:
    """Clear temporary files."""
    start_time = datetime.utcnow()
    total_freed = 0

    temp_dirs = [
        os.environ.get("TEMP", ""),
        os.environ.get("TMP", ""),
        r"C:\Windows\Temp",
    ]

    for temp_dir in temp_dirs:
        if not temp_dir or not os.path.exists(temp_dir):
            continue
        try:
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    filepath = os.path.join(root, file)
                    try:
                        size = os.path.getsize(filepath)
                        os.remove(filepath)
                        total_freed += size
                    except (OSError, PermissionError):
                        continue
        except (OSError, PermissionError):
            continue

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    return RepairActionResult(
        action_id=action.id,
        success=True,
        output=f"Cleared temporary files, freed {total_freed / (1024*1024):.1f} MB",
        duration_ms=duration_ms,
    )


async def handle_empty_recycle_bin(action: RepairAction) -> RepairActionResult:
    """Empty the Recycle Bin."""
    start_time = datetime.utcnow()

    script = """
    $shell = New-Object -ComObject Shell.Application
    $recycleBin = $shell.Namespace(0xA)
    $recycleBin.Items() | ForEach-Object { $_.InvokeVerb('Delete') }
    """

    code, stdout, stderr = await _run_powershell(script)

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="Recycle Bin emptied successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to empty Recycle Bin: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_reset_network_adapter(action: RepairAction) -> RepairActionResult:
    """Reset network adapter."""
    start_time = datetime.utcnow()

    # Disable then enable network adapters
    script = """
    $adapters = Get-NetAdapter | Where-Object { $_.Status -ne 'Disconnected' }
    foreach ($adapter in $adapters) {
        Disable-NetAdapter -Name $adapter.Name -Confirm:$false -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
        Enable-NetAdapter -Name $adapter.Name -Confirm:$false -ErrorAction SilentlyContinue
    }
    """

    code, stdout, stderr = await _run_powershell(script, timeout=120)

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="Network adapters reset successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to reset network adapters: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_renew_dhcp_lease(action: RepairAction) -> RepairActionResult:
    """Renew DHCP lease."""
    start_time = datetime.utcnow()

    code, stdout, stderr = await _run_command(["ipconfig", "/renew"])

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="DHCP lease renewed successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to renew DHCP lease: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_run_chkdsk(action: RepairAction) -> RepairActionResult:
    """Schedule chkdsk on next boot."""
    start_time = datetime.utcnow()

    # Get system drive
    system_drive = os.environ.get("SystemDrive", "C:")

    code, stdout, stderr = await _run_powershell(
        f"chkdsk {system_drive} /f /r /x",
        timeout=300
    )

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0 or "scheduled" in stdout.lower():
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output=f"Chkdsk scheduled on {system_drive} for next reboot",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to schedule chkdsk: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_sfc_scannow(action: RepairAction) -> RepairActionResult:
    """Run System File Checker."""
    start_time = datetime.utcnow()

    code, stdout, stderr = await _run_command(["sfc", "/scannow"], timeout=600)

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="SFC scan completed successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"SFC scan failed: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_dism_restorehealth(action: RepairAction) -> RepairActionResult:
    """Run DISM RestoreHealth."""
    start_time = datetime.utcnow()

    code, stdout, stderr = await _run_command(
        ["dism", "/online", "/cleanup-image", "/restorehealth"],
        timeout=600
    )

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="DISM RestoreHealth completed successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"DISM RestoreHealth failed: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_clear_windows_update_cache(action: RepairAction) -> RepairActionResult:
    """Clear Windows Update cache."""
    start_time = datetime.utcnow()

    script = """
    Stop-Service wuauserv -Force -ErrorAction SilentlyContinue
    Stop-Service bits -Force -ErrorAction SilentlyContinue
    Remove-Item -Path "C:\\Windows\\SoftwareDistribution\\*" -Recurse -Force -ErrorAction SilentlyContinue
    Start-Service wuauserv -ErrorAction SilentlyContinue
    Start-Service bits -ErrorAction SilentlyContinue
    """

    code, stdout, stderr = await _run_powershell(script)

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="Windows Update cache cleared successfully",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to clear Windows Update cache: {stderr}",
            duration_ms=duration_ms,
        )


async def handle_disable_startup_program(action: RepairAction) -> RepairActionResult:
    """Disable a startup program."""
    start_time = datetime.utcnow()

    # Extract program name from description
    program_name = action.description.replace("Disable startup program: ", "")

    script = f"""
    $task = Get-ScheduledTask | Where-Object {{ $_.TaskName -like '*{program_name}*' }}
    if ($task) {{
        Disable-ScheduledTask -TaskName $task.TaskName -ErrorAction Stop
    }}
    """

    code, stdout, stderr = await _run_powershell(script)

    duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    if code == 0:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output=f"Startup program '{program_name}' disabled",
            duration_ms=duration_ms,
        )
    else:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error=f"Failed to disable startup program: {stderr}",
            duration_ms=duration_ms,
        )


# --- Registry Function ---

def register_system_actions(registry: "RepairRegistry") -> None:
    """Register all system repair action handlers."""
    registry.register("restart_service", handle_restart_service)
    registry.register("flush_dns_cache", handle_flush_dns_cache)
    registry.register("clear_temp_files", handle_clear_temp_files)
    registry.register("empty_recycle_bin", handle_empty_recycle_bin)
    registry.register("reset_network_adapter", handle_reset_network_adapter)
    registry.register("renew_dhcp_lease", handle_renew_dhcp_lease)
    registry.register("run_chkdsk", handle_run_chkdsk)
    registry.register("sfc_scannow", handle_sfc_scannow)
    registry.register("dism_restorehealth", handle_dism_restorehealth)
    registry.register("clear_windows_update_cache", handle_clear_windows_update_cache)
    registry.register("disable_startup_program", handle_disable_startup_program)