"""Read-only system metrics gathered with psutil."""

import os
from pathlib import Path
from typing import Any

import psutil


def get_system_info() -> dict[str, Any]:
    disk_path = Path.home().anchor or os.path.abspath(os.sep)
    disk = psutil.disk_usage(disk_path)
    processes = []
    for process in psutil.process_iter(["pid", "name", "memory_percent"]):
        try:
            info = process.info
            processes.append(
                {
                    "pid": info["pid"],
                    "name": info.get("name") or "Unknown",
                    "memory_percent": round(info.get("memory_percent") or 0.0, 2),
                }
            )
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            continue

    processes.sort(key=lambda item: item["memory_percent"], reverse=True)
    virtual_memory = psutil.virtual_memory()
    return {
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory": {
            "total_bytes": virtual_memory.total,
            "available_bytes": virtual_memory.available,
            "percent": virtual_memory.percent,
        },
        "disk": {
            "path": disk_path,
            "total_bytes": disk.total,
            "free_bytes": disk.free,
            "percent": disk.percent,
        },
        "processes": processes[:10],
    }
