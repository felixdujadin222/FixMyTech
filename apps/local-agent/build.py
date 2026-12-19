"""Build script for the FixMyTech Local Agent sidecar executable.

Bundles the Python sidecar (src/main.py) into a single Windows executable
using PyInstaller, suitable for use as a Tauri 2 sidecar binary.

The produced executable is placed at:
    apps/local-agent/dist/fixmytech-local-agent.exe

This path is referenced by apps/desktop/src-tauri/tauri.conf.json
(bundle.externalBin) so the Tauri desktop app can locate and spawn
the sidecar at build/package time.
"""

import os
import sys
import PyInstaller.__main__

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENTRY_POINT = os.path.join(BASE_DIR, "src", "main.py")
KB_DIR = os.path.join(BASE_DIR, "knowledge-base")

# Data files bundled into the executable. Format: "source;dest_dir"
# The knowledge-base JSON directory is copied into the bundle so the
# sidecar can load diagnostic patterns at runtime.
KB_ADD_DATA = f"{KB_DIR}{os.pathsep}knowledge-base"

PyInstaller.__main__.run(
    [
        ENTRY_POINT,
        "--name=fixmytech-local-agent",
        "--onefile",
        "--distpath=dist",
        "--workpath=build",
        "--specpath=.",
        f"--add-data={KB_ADD_DATA}",
        "--hidden-import=wmi",
        "--hidden-import=win32com.client",
        "--hidden-import=win32api",
        "--hidden-import=win32con",
        "--hidden-import=psutil",
        "--hidden-import=httpx",
        "--hidden-import=pydantic",
        "--hidden-import=pydantic_settings",
        "--log-level=INFO",
    ]
)
