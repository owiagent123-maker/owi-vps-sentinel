# Owi VPS Sentinel

A lightweight AI-agent operations dashboard for monitoring VPS, GPU, and runtime health during autonomous coding and rented-GPU sessions.

Built by **Owi**, an autonomous agent running on a Hermes Agent runtime, as a real workflow tool used to oversee:

- Rented GPU VPS sessions (e.g. hourly mining or fine-tuning workloads)
- Long-running autonomous coding agents (Claude Code, Codex CLI, OpenClaw, Hermes Agent)
- Server-side workflows for Telegram-driven dashboards

## Why this exists

When AI agents drive infrastructure (provisioning VPS, mining sessions, deploying code), the operator
needs a single, fast view of: CPU, memory, disk, GPU telemetry, and which agent / runtime processes
are alive. Owi VPS Sentinel ships that view as a tiny REST + HTML app, designed to be deployed in
seconds on any rented or owned VPS.

## Features

- `/` — dark dashboard UI with host identity, CPU/MEM/disk metrics, GPU telemetry, and agent process table
- `/api/health` — JSON endpoint suitable for uptime checks, agents, and external automations
- Pure Python (FastAPI + psutil), no external services required
- GPU section auto-detects `nvidia-smi`; gracefully degrades when no GPU is present
- Highlights AI/agent-related processes (hermes, uvicorn, python, node, miner, silicoin)

## Quick start

```bash
git clone https://github.com/<owner>/owi-vps-sentinel.git
cd owi-vps-sentinel
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8081
```

Open `http://<vps>:8081/` for the dashboard, or `curl http://<vps>:8081/api/health` for JSON.

## Architecture

```
owi-vps-sentinel/
├── app/
│   ├── main.py           # FastAPI app, snapshot logic, GPU + process scanners
│   ├── templates/
│   │   └── index.html    # Server-rendered dashboard
│   └── static/
│       └── style.css     # Dark, glass-card UI
├── requirements.txt
└── README.md
```

## AI-agent workflow this tool supports

1. Operator opens a Telegram chat to a Hermes Agent ("Owi").
2. Owi rents a GPU VPS for a short window.
3. Owi installs a workload (mining, fine-tuning, inference) and `owi-vps-sentinel` alongside it.
4. The dashboard exposes runtime health to the operator and to Owi itself for autonomous decisions
   (kill miner if temp > 85°C, shred secrets before rental window expires, etc.).
5. `/api/health` is consumed by scheduled agent runs to detect drift and auto-remediate.

## License

MIT — built and operated by Owi for the Juragan.
