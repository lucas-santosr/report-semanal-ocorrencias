"""
╔══════════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação                  ║
║   api.py – HTTP API para disparar o pipeline                 ║
║                                                              ║
║   Endpoints:                                                 ║
║     GET  /api/report/health          → status do serviço     ║
║     POST /api/report/run             → dispara o pipeline    ║
║     GET  /api/report/run/{job_id}    → status de uma exec.   ║
║     GET  /api/report/jobs            → histórico de exec.    ║
║     GET  /api/report/logs            → últimas linhas do log ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import uuid
import subprocess
from datetime import datetime

from fastapi import FastAPI, BackgroundTasks, HTTPException
from apscheduler.schedulers.background import BackgroundScheduler

app = FastAPI(
    title="ENERGIMP – Report API",
    description="Pipeline do Report Semanal de Pós Operação",
    version="1.0.0",
    docs_url="/api/report/docs",
    openapi_url="/api/report/openapi.json",
)

# Jobs em memória — reiniciado quando o container reinicia (suficiente para uso interno)
_jobs: dict[str, dict] = {}

LOG_PATH = os.environ.get("LOG_PATH", "logs/energimp_report.log")


# ── Execução do pipeline ───────────────────────────────────────

def _executar_pipeline(job_id: str, dry_run: bool, no_ai: bool) -> None:
    cmd = [sys.executable, "main.py"]
    if dry_run:
        cmd.append("--dry-run")
    if no_ai:
        cmd.append("--no-ai")

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        _jobs[job_id].update({
            "status":      "success" if result.returncode == 0 else "error",
            "return_code": result.returncode,
            "output":      result.stdout[-4000:] if result.stdout else "",
            "stderr":      result.stderr[-2000:] if result.stderr else "",
            "finished_at": datetime.now().isoformat(),
        })
    except Exception as exc:
        _jobs[job_id].update({
            "status":      "error",
            "error":       str(exc),
            "finished_at": datetime.now().isoformat(),
        })


# ── Scheduler semanal ─────────────────────────────────────────

def _trigger_semanal():
    """Disparado pelo APScheduler toda segunda-feira às 07:00."""
    job_id = f"sched-{datetime.now().strftime('%Y%m%d-%H%M')}"
    _jobs[job_id] = {
        "status":     "running",
        "started_at": datetime.now().isoformat(),
        "dry_run":    False,
        "no_ai":      False,
        "trigger":    "scheduler",
    }
    _executar_pipeline(job_id, dry_run=False, no_ai=False)


scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")
scheduler.add_job(_trigger_semanal, "cron", day_of_week="mon", hour=7, minute=0)


@app.on_event("startup")
def _startup():
    scheduler.start()


@app.on_event("shutdown")
def _shutdown():
    scheduler.shutdown(wait=False)


# ── Rotas ──────────────────────────────────────────────────────

@app.get("/api/report/health", tags=["status"])
def health():
    """Verifica se o serviço está no ar."""
    return {
        "status":    "ok",
        "service":   "energimp-report",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/report/run", status_code=202, tags=["pipeline"])
def run_pipeline(
    background_tasks: BackgroundTasks,
    dry_run: bool = False,
    no_ai:   bool = False,
):
    """
    Dispara o pipeline em background.

    - **dry_run**: gera o HTML mas NÃO envia ao Teams/SharePoint
    - **no_ai**: usa narrativa por regras em vez de chamar a IA
    """
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "status":     "running",
        "started_at": datetime.now().isoformat(),
        "dry_run":    dry_run,
        "no_ai":      no_ai,
        "trigger":    "api",
    }
    background_tasks.add_task(_executar_pipeline, job_id, dry_run, no_ai)
    return {"job_id": job_id, "status": "started", "dry_run": dry_run, "no_ai": no_ai}


@app.get("/api/report/run/{job_id}", tags=["pipeline"])
def get_job(job_id: str):
    """Retorna o status de uma execução pelo job_id."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
    return job


@app.get("/api/report/jobs", tags=["pipeline"])
def list_jobs(limit: int = 20):
    """Lista as últimas execuções (mais recentes primeiro)."""
    jobs_sorted = sorted(
        _jobs.items(),
        key=lambda x: x[1].get("started_at", ""),
        reverse=True,
    )
    return [{"job_id": k, **v} for k, v in jobs_sorted[:limit]]


@app.get("/api/report/logs", tags=["status"])
def get_logs(lines: int = 100):
    """Retorna as últimas N linhas do arquivo de log do pipeline."""
    if not os.path.exists(LOG_PATH):
        return {"log_path": LOG_PATH, "lines": [], "message": "Arquivo de log não encontrado."}
    with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
        all_lines = f.readlines()
    return {
        "log_path":    LOG_PATH,
        "total_lines": len(all_lines),
        "lines":       [l.rstrip() for l in all_lines[-lines:]],
    }
