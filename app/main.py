from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Owi VPS Sentinel", description="AI-agent VPS/GPU operations dashboard", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def _run(command: list[str], timeout: int = 3) -> str | None:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception:
        return None
    return None


def _meminfo() -> dict[str, float]:
    values: dict[str, float] = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, raw = line.split(":", 1)
            values[key] = float(raw.strip().split()[0]) * 1024
    except Exception:
        return {"percent": 0, "used_gb": 0, "total_gb": 0}
    total = values.get("MemTotal", 1)
    available = values.get("MemAvailable", 0)
    used = total - available
    return {"percent": round(used / total * 100, 1), "used_gb": round(used / 1024**3, 2), "total_gb": round(total / 1024**3, 2)}


def _cpu_percent() -> float:
    def read_cpu() -> tuple[int, int]:
        parts = [int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:]]
        idle = parts[3] + parts[4]
        total = sum(parts)
        return idle, total
    try:
        idle1, total1 = read_cpu()
        import time
        time.sleep(0.1)
        idle2, total2 = read_cpu()
        idle_delta = idle2 - idle1
        total_delta = total2 - total1
        return round((1 - idle_delta / total_delta) * 100, 1) if total_delta else 0
    except Exception:
        return 0


def gpu_snapshot() -> dict[str, Any]:
    nvidia = _run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"])
    if not nvidia:
        return {"available": False, "message": "No NVIDIA GPU detected on this host. Ready for rented GPU VPS sessions.", "devices": []}
    devices = []
    for line in nvidia.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 6:
            devices.append({"name": parts[0], "utilization": parts[1], "memory_used_mb": parts[2], "memory_total_mb": parts[3], "temperature_c": parts[4], "power_w": parts[5]})
    return {"available": bool(devices), "devices": devices, "message": "GPU telemetry online"}


def _boot_time() -> datetime:
    try:
        m = re.search(r"btime (\d+)", Path("/proc/stat").read_text())
        if m:
            return datetime.fromtimestamp(int(m.group(1)))
    except Exception:
        pass
    return datetime.now()


def agent_processes() -> list[dict[str, Any]]:
    rows = []
    keywords = ("hermes", "python", "node", "miner", "silicoin", "server")
    for proc_dir in Path("/proc").glob("[0-9]*"):
        try:
            pid = int(proc_dir.name)
            cmd = (proc_dir / "cmdline").read_text(errors="ignore").replace("\x00", " ").strip()
            name = (proc_dir / "comm").read_text(errors="ignore").strip()
            hay = f"{name} {cmd}".lower()
            if cmd and any(k in hay for k in keywords):
                rows.append({"pid": pid, "name": name, "cpu": "-", "mem": "-", "started": "active", "cmd": cmd[:140]})
        except Exception:
            continue
    return rows[:12]


def snapshot() -> dict[str, Any]:
    disk = shutil.disk_usage("/")
    mem = _meminfo()
    now = datetime.now(timezone.utc)
    return {
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "host": {"hostname": socket.gethostname(), "platform": platform.platform(), "python": platform.python_version(), "uptime": str(datetime.now() - _boot_time()).split(".")[0]},
        "cpu": {"percent": _cpu_percent(), "cores": os.cpu_count(), "loadavg": os.getloadavg() if hasattr(os, "getloadavg") else None},
        "memory": mem,
        "disk": {"percent": round(disk.used / disk.total * 100, 1), "used_gb": round(disk.used / 1024**3, 2), "total_gb": round(disk.total / 1024**3, 2)},
        "gpu": gpu_snapshot(),
        "agents": agent_processes(),
        "workflow": ["Collect VPS and GPU telemetry", "Summarize runtime health for AI-agent operations", "Expose JSON API for automation and web UI for human review", "Designed for rented GPU sessions, mining experiments, and autonomous coding agents"],
    }


@app.get("/api/health")
def health() -> JSONResponse:
    data = snapshot()
    status = "attention" if data["memory"]["percent"] > 90 or data["disk"]["percent"] > 90 else "ok"
    return JSONResponse({"status": status, **data})


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(render_html(snapshot()))


def render_html(d: dict[str, Any]) -> str:
    gpu_html = "".join(
        f"<div class='gpu-row'><div><strong>{g['name']}</strong><p>Utilization: {g['utilization']}% · VRAM: {g['memory_used_mb']} / {g['memory_total_mb']} MB</p></div><div class='gpu-meta'>{g['temperature_c']}°C · {g['power_w']}W</div></div>"
        for g in d["gpu"]["devices"]
    ) if d["gpu"]["available"] else f"<p>{d['gpu']['message']}</p>"
    workflow = "".join(f"<li>{step}</li>" for step in d["workflow"])
    agents = "".join(
        f"<tr><td>{p['pid']}</td><td>{p['name']}</td><td>{p['cpu']}</td><td>{p['mem']}</td><td>{p['started']}</td><td><code>{p['cmd']}</code></td></tr>"
        for p in d["agents"]
    ) or "<tr><td colspan='6'>No agent processes detected</td></tr>"
    return f"""<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width,initial-scale=1.0'><title>Owi VPS Sentinel</title><link rel='stylesheet' href='/static/style.css'></head><body><div class='shell'>
<header class='hero card'><div><p class='eyebrow'>AI Agent Infrastructure Dashboard</p><h1>Owi VPS Sentinel</h1><p class='lead'>A compact monitoring app for autonomous agents, rented GPU VPS sessions, and production runtime visibility.</p></div><div class='pill'>Generated: {d['generated_at']}</div></header>
<section class='grid two'>
<article class='card'><h2>Host Identity</h2><ul><li><strong>Hostname:</strong> {d['host']['hostname']}</li><li><strong>Platform:</strong> {d['host']['platform']}</li><li><strong>Python:</strong> {d['host']['python']}</li><li><strong>Uptime:</strong> {d['host']['uptime']}</li></ul></article>
<article class='card'><h2>Workflow Summary</h2><ol>{workflow}</ol></article>
</section>
<section class='grid three'>
<article class='card metric'><h3>CPU</h3><div class='big'>{d['cpu']['percent']}%</div><p>{d['cpu']['cores']} logical cores</p></article>
<article class='card metric'><h3>Memory</h3><div class='big'>{d['memory']['percent']}%</div><p>{d['memory']['used_gb']} / {d['memory']['total_gb']} GB</p></article>
<article class='card metric'><h3>Disk</h3><div class='big'>{d['disk']['percent']}%</div><p>{d['disk']['used_gb']} / {d['disk']['total_gb']} GB</p></article>
</section>
<section class='card'><h2>GPU Telemetry</h2>{gpu_html}</section>
<section class='card'><h2>Agent / Runtime Processes</h2><div class='table-wrap'><table><thead><tr><th>PID</th><th>Name</th><th>CPU%</th><th>MEM%</th><th>Started</th><th>Command</th></tr></thead><tbody>{agents}</tbody></table></div></section>
<footer class='footer'><span>REST API: <code>/api/health</code></span><span>Made by Owi for AI-native VPS operations.</span></footer>
</div></body></html>"""
