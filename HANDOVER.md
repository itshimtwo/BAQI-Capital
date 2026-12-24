# BAQI Capital handover

This document is the starting point for a fresh Codex session. Read it together with `AGENTS.md`, `README.md`, and `PROTOCOL.md` before changing the project.

## Owner intent and scope

BAQI Capital is an experimental autonomous AI trading research laboratory operated under The Vision Group. The current phase is strictly simulated. It must not connect to a broker, bank account, payment service, live market execution endpoint, leverage, margin, borrowing, deposits, withdrawals, or real financial transactions. No official 40-day experiment has started.

The long-term concept is a system that researches market behaviour, proposes and compares strategies, makes simulated buy/sell/hold/avoid decisions, models execution costs, learns from recorded outcomes, and remains inside independent deterministic risk controls. Profit is not promised and must never be fabricated.

The owner requested a premium private dashboard, persistent simulation records, historical replay, synthetic scenarios, daily Overwatch reporting at 18:00 Europe/London, versioned changes, tests, deployment documentation, and a future migration path to a persistent cloud host. The owner later specified that local development must work natively on Windows with Python, a virtual environment, and SQLite. Docker, WSL, and Linux are optional for future cloud deployment only.

## Non-negotiable operating rules

- Simulation only until the owner explicitly approves a future phase.
- The risk engine remains separate from strategy and learning code.
- No live trading transition can happen autonomously.
- Never add broker, bank, payment, leverage, borrowing, deposit, withdrawal, or fund-transfer functionality.
- Preserve audit history. Events are append-only in normal operation.
- Do not commit `.env`, credentials, private configuration, `data/`, or generated secrets.
- Do not purchase services, enable billing, create financial accounts, or configure cloud infrastructure without explicit owner approval.
- Every completed and tested change must be committed and pushed to the existing `origin` GitHub repository before it is reported complete. Never leave completed work uncommitted or unsynchronized.
- Before the official experiment, the proposed gates in `PROTOCOL.md` require owner approval and independent evaluation isolation. Missing evidence is a failed or inconclusive gate, never a pass.

## Repository and synchronization

- GitHub repository: `https://github.com/itshimtwo/BAQI-Capital`
- Branch: `main`
- Remote: `origin`
- Latest synchronized commit at handover: `ff55523`
- The working tree was clean after the latest push.
- Do not create another repository.

## Current architecture

### Simulation and risk

- `engine.py` generates seeded synthetic prices or consumes one historical observation at a time. It rotates through Bull, Sideways, Bear, Volatile, Thin, and Crash regimes for the Mixed scenario.
- The strategy layer compares Trend 5, Trend 12, Reversal, and Cash using discounted shadow scores and turnover penalties. It uses only observations already seen and has one-bar execution delay.
- `risk.py` is deterministic long-only accounting. It enforces virtual cash, no borrowing, configurable exposure capped at 25%, peak drawdown capped at 8%, starting-capital loss capped at 5%, £1 minimum entries, 0.001 unit increments, trading fees, spread, slippage, and risk-lock liquidation.
- The current cost model charges 10 basis points per side plus 5 basis points half-spread and 3 basis points slippage, with higher spread/slippage in Thin markets.
- `replay.py` validates a timestamped `time,close` CSV, requires strictly increasing timezone-aware timestamps and positive prices, records SHA-256 provenance, and prevents future rows from reaching the engine.

### Persistence and reporting

- `store.py` owns SQLite schema version 1, WAL mode, atomic checkpoints, immutable event triggers, health heartbeat, daily backup creation, and 18:00 Europe/London cumulative report logging.
- The default database is `data/lab.db`, which is ignored by Git.
- The worker advances a running simulation every five seconds. A worker error pauses the run and records an error event.
- Reports include balance, P&L, return, drawdown, exposure, wins/losses, fees, strategy P&L, risk lock state, worker lag, errors, and a recommendation.

### Dashboard and security

- `app.py` serves the private dashboard on `127.0.0.1:8000` and has a native `python app.py` entry point.
- Basic authentication uses username `admin` and the local `BAQI_KEY` environment variable. Keys must be at least 24 characters and must never be committed.
- The dashboard has Overview, Portfolio, Trading activity, AI intelligence, Overwatch, Infrastructure, and Controls sections.
- POST controls require the `X-Lab: simulation` header and validate run IDs and configuration limits.
- Security headers include no-store caching, frame denial, and a restrictive content security policy.

## Local Windows operation

The supported local workflow uses Python 3.14 for Windows and SQLite bundled with Python. Docker, WSL, and Linux are not required.

```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/itshimtwo/BAQI-Capital.git
Set-Location .\BAQI-Capital
Set-ExecutionPolicy -Scope Process Bypass
.\start.ps1
```

`start.ps1` creates `.venv`, installs `requirements.txt`, creates `.env` with a random key when absent, starts `store.py` and `app.py` as separate native Python processes, and opens the dashboard. Sign in at `http://127.0.0.1:8000` as `admin` using the value after `BAQI_KEY=` in `.env`.

Stop native processes with:

```powershell
.\stop.ps1
```

Run the test suite with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The supported native smoke test and the full suite passed at handover. The suite currently contains 42 passing tests covering deterministic paths, risk limits, HTTP controls, reports, backups, replay, and recovery.

## Docker and future deployment

`Dockerfile` and `compose.yaml` remain for a future persistent cloud or deployment rehearsal. They are optional and must not be described as required for Windows development. Compose runs a dashboard and worker with a persistent volume, restart policies, health checks, read-only containers, dropped capabilities, and loopback port binding.

No Vercel project, Hostinger deployment, DNS record, cloud VM, billing account, Ollama service, broker account, or public domain has been configured. Do not configure any of these without explicit owner approval. Do not expose the Basic-auth dashboard publicly. A future public/private gateway would require HTTPS, MFA, rate limiting, and careful secret management.

## Experiment protocol

`PROTOCOL.md` contains proposed pass/fail gates and the 40-day structure. It is awaiting owner approval. The proposal includes net profitability after costs, maximum drawdown, risk-adjusted return, benchmark comparison, scenario coverage, sensitivity runs, reliability, audit completeness, and unseen-data performance.

Days 1–30 would permit documented development review. Before days 31–40, the image, model, parameters, and risk configuration must be sealed, deployment access revoked, learning disabled, and holdout data made independently inaccessible. Emergency shutdown remains available. The final report must reconcile all fills and score only the sealed holdout window.

## Development workflow for the next session

1. Read this file, `AGENTS.md`, `README.md`, and `PROTOCOL.md`.
2. Run `git status -sb` and verify the current branch is `main` with remote `origin`.
3. Use the native Windows path for local work unless the owner explicitly requests deployment rehearsal.
4. Before modifying code, run `python -m pytest -q` in the active virtual environment and record the baseline.
5. Keep strategy, learning, accounting, and risk controls separate. Add tests for every behaviour change.
6. Review `git diff --check`, run the full tests, and perform an appropriate native smoke test.
7. Inspect for secrets and generated data before staging. Never stage `.env` or `data/`.
8. Commit the completed tested change with a descriptive message and push `origin main`.
9. Verify `git status -sb` is clean and compare `git ls-remote origin refs/heads/main` with the local commit.
10. Report the commit, tests, any known limitations, and whether the official experiment remains blocked.

## Outstanding tasks

### Continuation on 2026-12-24

Historical replay now validates the entire CSV even after a risk halt, preserves `Stopped` status, rejects malformed headers/row widths, and supports UTF-8 BOM files. Invalid imports roll back without changing prior runs or events. See `reviews/2026-12-24.md` for evidence. The suite now has 59 passing tests. This session used native Windows Python 3.12.10; Python 3.14 verification remains outstanding. No official experiment or external deployment was started. The earlier synchronized commit and test count above describe the previous session.


- Obtain owner approval for the numerical evaluation gates in `PROTOCOL.md`.
- Add an explicit experiment scheduler and a separate sealed holdout evaluator.
- Validate licensed genuine historical datasets and their provenance.
- Add benchmark calculations, calibration checks, scenario manifests, and long-duration replay tests.
- Test restart, backup restore, disk-full behaviour, malformed input, and process failure injection on Windows.
- Add pagination and incremental dashboard reporting for long runs.
- Consider an independent immutable evidence destination before any official experiment.
- Evaluate a local Ollama commentary or research component only after it is isolated from execution and risk enforcement.
- Reassess cloud hosting only after the owner approves a provider and any billing or account changes.

## Handover warning

The application is a tested simulation laboratory, not a validated profitable trading system. Do not start the 40-day experiment, connect financial services, or claim performance beyond the recorded simulated evidence without the owner’s explicit approval and the isolation procedure above.
