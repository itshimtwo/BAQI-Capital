# BAQI Capital
Private simulation laboratory. Build sequence: deterministic replay and risk checks, online strategy selection, authenticated console, durable worker and review, deployment rehearsal, then independent evaluation infrastructure. See PROTOCOL.md for proposed gates.

## Run locally on Windows
Install Git for Windows and Python 3.14 for Windows. Docker, WSL and Linux are not required for local development. Clone this repository into Documents from PowerShell:
```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/itshimtwo/BAQI-Capital.git
Set-Location .\BAQI-Capital
```
From the repository folder, execute `Set-ExecutionPolicy -Scope Process Bypass` if PowerShell blocks scripts, then run `.\start.ps1`. The script creates `.venv`, installs the Python dependencies, creates a local `.env` file if needed, starts the SQLite worker and Flask dashboard, and opens the dashboard. Keep `.env` private. It is ignored by Git and must never be uploaded.

To stop the native processes, run `.\stop.ps1`. Data remains in `data\`. To run tests, use `.\.venv\Scripts\python.exe -m pytest -q`.

SQLite is included with Python, so no database server is needed. The dashboard binds to `127.0.0.1` only. The worker and dashboard are separate native Python processes and restart automatically only when you run `start.ps1` again.

## Optional Docker deployment
Docker Compose remains in the repository for a future cloud deployment. It is not part of the Windows development setup and is not required to run or test BAQI Capital locally. On a machine that already has Docker Desktop, use `docker compose up -d --build` and `docker compose down` as an optional deployment rehearsal.

On Linux or macOS use the commands below. Keep the generated password private. Generate once.
```sh
umask 077
test -f .env || echo "BAQI_KEY=$(openssl rand -hex 32)" > .env
docker compose up -d --build
docker compose ps
```
Open http://127.0.0.1:8000 and sign in as **admin** with the value after BAQI_KEY= in .env. The first run is a paused 180-bar synthetic replay with seed 42. Controls creates fresh paused runs. Start advances one bar every five seconds. Stop permanently freezes the selected current run including any open virtual holdings. Pause is reversible. Select earlier runs by number, download the complete event log under Trading activity. Use `docker compose down` to stop services while keeping the volume. Never remove the volume.

For a remote Linux host keep port 8000 bound to loopback. Use SSH key access and `ssh -N -L 8000:127.0.0.1:8000 user@host`. Never expose Basic auth over public HTTP. Keep secrets out of Git and rotate by replacing .env and recreating the dashboard. No domain or public ingress configured. Before exposing capital.webvision.space require HTTPS and a private identity gateway with MFA and rate limits.

## Components and evidence
- engine.py generates seeded prices or consumes one timestamped observation at a time. Two trend windows, mean reversion and cash compete via discounted shadow returns with turnover penalties and one-bar execution delay. Scores persist within each run. They are descriptive signals, not calibrated forecasts. No LLM required. Future optional Ollama commentary must be isolated from execution.
- risk.py enforces long-only cash accounting. Hard maxima are 25% exposure, 8% peak drawdown and 5% loss from starting capital. Entries target 90% of permitted exposure. A breach forces exit at observed prices, with gaps and fees able to exceed stop thresholds. No margin or transfers. Model charges 10 bp fees per side plus 5 bp half-spread and 3 bp slippage, rising to 40 and 20 bp respectively in thin markets. £1 minimum entry and 0.001 unit increments. No partial fills. One synthetic index per run.
- store.py owns schema v1, an atomic checkpoint per bar and append-only SQLite event triggers. One worker only. SQLite WAL suits a single local writer. Database administrators can still tamper with files. For official evidence require independent immutable storage. Daily backups share the volume. Copy them off-host securely and verify integrity before recovery. Restore to a fresh volume with services stopped using a verified backup as lab.db, preserve the old volume. Health checks detect stalled services, restart policy handles process exits. A caught worker error pauses the run for inspection.
- app.py serves all seven dashboard sections. Metrics refer to the container host. A full event scan per refresh suits short sandbox runs only. Before extended operation add pagination, incremental reporting, retention capacity checks and external uptime monitoring.

## Historical replay
Replay validates every CSV row, including rows after a risk halt; malformed input rolls back the import. Headers must be unique and include `time,close`, and row widths must match the header. UTF-8 files with a byte-order mark are supported. A risk-halted run retains `Stopped` status and receives no further observations, while a fully consumed run is `Complete`.

In the activated virtual environment, pause the worker and run `python replay.py prices.csv "provider, instrument, GBP, interval, retrieval date"` for a local database. CSV must contain time,close with strictly increasing timezone-aware ISO timestamps and positive GBP closes. Verify licensing, authenticity and adjustments separately. No genuine history bundled. File hash and supplied provenance are stored. Replay imports one file transactionally and stops on risk lock. For large files use a separate offline database.

## Overwatch
At 18:00 Europe/London the worker writes a cumulative snapshot for the latest run, catching up later the same evening. For manual Codex review use the dashboard Overwatch tab or run
```sh
docker compose exec worker python -c 'import store,json; db=store.connect(); run,s=store.latest(db); print(json.dumps(store.report(db,run,s),indent=2))'
docker compose logs --tail 100 worker
git log -5 --oneline
```
Compare with yesterday, reconcile realised and open P&L and fees against the audit export, investigate locks and errors. During development only, record date, run, observations, hypothesis and before/after tests in reviews/YYYY-MM-DD.md and commit with any justified change. Keep raw logs private. No automated Codex reviewer is active.

## Verification and roadmap
Use Python 3.14, `python -m pip install -r requirements.txt pytest==9.2.0` and `python -m pytest -q`. Sandbox milestones include deterministic simulation, dashboard, reporting and Docker rehearsal. Next validate licensed datasets, implement independent experiment scheduling, benchmarking and sealed evaluation per PROTOCOL.md, test prolonged operation, restore and failure injection. No approved experiment yet. Future funding stages are outside this software.

## Hosting options
A single persistent Linux VM can run the stack without a separate Vercel deployment. A sleeping Codespace is unsuitable for continuous operation. [Google Cloud trial](https://cloud.google.com/free/docs/free-cloud-features) offers eligible new customers $300 for 90 days with billing setup. [Azure for Students](https://azure.microsoft.com/en-us/free/students/) is an alternative subject to school verification. Verify current eligibility, storage, network charges, remaining credit and expiry before provisioning. No guarantee of zero cost. Obtain approval before any billing or account commitment.
