# DataMind AI
**Autonomous multi-agent data engineering, intelligence & governance platform** — an evolution of the *Clean DataFrame Agent* (Team 12) from a CSV cleaner into a system that **understands → diagnoses → simulates → verifies/repairs → generates pipelines → monitors & learns**.

> Original authors: KORADA SARVAN SRI · PARAVADA JAGADEESWARI · LAKKOJI PRASANNA SAI LAKSHMI · CHILAKALAPUDI VARSHIK RAM. The original agents (`agents/profiler.py`, `cleaner.py`, `recommender.py`, `main.py`) are kept unchanged and are used as the **baseline** in the benchmarking lab.

## Quick start
```bash
pip install -r requirements.txt
python cli.py serve                    # dashboard + API on http://127.0.0.1:8000
python cli.py analyze samples/ravi_example.csv --apply-safe --out output/
python cli.py benchmark --rows 400 --trials 3
python -m pytest tests -q              # 38 tests
python -m mcp_servers.datamind_mcp     # MCP server (stdio) for Claude Desktop / other agents
docker compose up --build              # auth + scheduler enabled (Docker files not executed in my build sandbox)
```
Try `samples/ravi_example.csv` — it is the exact example from the roadmap (duplicate-like rows, `Inda` typo, missing age, age 250).

## The DataMind intelligence cycle (what actually runs)
| Stage | Agents | What happens |
|---|---|---|
| 1 Understand | Ingestion · Profiling · Schema Discovery · Governance · Integration | multi-format load, encoding/delimiter detection, semantic column meaning (`DOB`≡`Birth_Date`), keys/relationships, PII detection |
| 2 Diagnose | Anomaly Detection · Data Quality · Root-Cause | rules + robust stats + Isolation Forest + LOF + unit-scale errors; six-dimension **Data Trust Score** with evidence; "why did the data change" |
| 3 Simulate | Data Cleaning · Repair Simulation | confidence/risk-scored proposals; **counterfactual scenarios** with back-tested accuracy; **digital-twin** sandbox |
| 4 Verify & repair | Repair Verification | independent sequential dry-run; blocks hallucinated ops, scope leaks, unproven duplicate drops, mass row loss; human confirmation for high-risk |
| 5 Generate | Pipeline · Documentation · Analytics · Visualization | runnable Python, SQL, data contract, dbt tests, Airflow DAG, column lineage (OpenLineage), data dictionary |
| 6 Monitor & learn | Monitoring · Reporting | baseline drift (PSI/KS), quality gate, decision memory + feedback, HTML/Excel reports |

Agents are **not prompts**: each class declares `requires`, `produces`, `tools`, input/output validation; the orchestrator derives the execution order from those declarations (topological), skips agents whose inputs are missing and records every step. LLMs (Gemini/OpenAI/Ollama, optional) only *explain* proposals or translate questions into a *validated plan*; they never apply changes, and only PII-sanitised metadata leaves the machine. Everything works offline with no API key.

## Design guarantees
* Original data is immutable; every approval creates a version → **undo / redo / rollback to any version**.
* Nothing changes without approval; ambiguous/high-risk changes (e.g. `01/03/2023` day-first vs month-first, >40 % imputation, near-duplicate merges) need explicit confirmation.
* Every cell change is logged: row, column, old, new, proposal, reason, actor, time (audit trail).
* Suspicious values are **flagged, never silently deleted**; impossible values (age 250) become missing then imputed; 10×/100×/1000× scale errors are rescaled with evidence.
* Dedup finds duplicates that only appear **after** other repairs (`Ravi/Inda` → `Ravi/India` → exact duplicate).
* Confidence is a heuristic, adjusted by decision memory (prior approvals/rejections on similar datasets). It is not a calibrated probability.

## Benchmark (reproducible: `python cli.py benchmark`) — `reports/benchmark_report.md`
Synthetic employees, 400 rows × 3 seeded trials, errors injected with known ground truth (8 % missing, 5 % typos, 5 % case, 5 % whitespace, 1.5 % outliers, 3 % exact + 3 % near duplicates, currency-text salaries).

| Strategy | Cells repaired to truth | Categorical repair acc. | Outliers neutralised | Collateral damage | Dups removed | Original rows lost | Downstream R² on clean holdout |
|---|---|---|---|---|---|---|---|
| none | 0 % | 3 % | 50 % | 0 % | 0 % | 0 | −950 |
| original rule-based agent | 0 % | 3 % | 50 % | 0 % | 50 % | 0 | −586 |
| **DataMind standard** | **87.5 %** | **95.5 %** | **100 %** | 0 % | 50 % | 0 | **0.961** |
| **DataMind full (confirmed)** | **87.7 %** | **95.5 %** | **100 %** | 0 % | **100 %** | 0 | **0.961** |

Detection: anomalies F1 **1.00** vs naive 3-σ **0.89**; duplicates recall **1.00** vs `pandas.duplicated()` **0.50**. Runtime ≈2 s for 400 rows.
**Read with care:** synthetic data and an error model I wrote; results on real data will be lower. Negative R² for baselines reflects ×100 salary outliers poisoning training. The Trust Score is the platform's own metric, so judge by the ground-truth columns. I did **not** compare against Great Expectations / Soda: they validate rather than repair, so a like-for-like repair comparison isn't meaningful.
Debugging the benchmark improved the system (runtime 41 s → 2 s; 16 wrongly merged rows → 0; salary-imputation MAE 14,175 → 3,216).

## What is implemented vs. the 110-item roadmap
**Implemented & tested:** multi-format ingestion (CSV/TSV, Excel multi-sheet, JSON nested + JSONL, Parquet, XML, SQLite, HTTP JSON API, chunked CSV, encoding/delimiter detection, multi-file upload, automatic merge by meaning/key) · profiling · semantic understanding · schema/PK/FK discovery · Trust Score · anomaly detection · typo/fuzzy-duplicate/semantic standardisation · date intelligence with ambiguity confirmation · ML imputation (only if it beats the median in CV) · confidence & evidence · cleaning-order optimisation · verification agent · before/after previews · undo/redo/rollback · versioning & diff · audit trail · counterfactual repair simulator · digital twin · root-cause agent · metric-change attribution · decision memory + feedback · PII detection/masking/RBAC/LLM-safe metadata · EDA, hypothesis tests (Bonferroni), trend, Holt forecasting, clustering, auto-ML (accuracy/precision/recall/F1/R²/MAE/RMSE), leakage & imbalance checks, permutation-importance explainability, drift · NL data questions · Python/SQL/contract/dbt/Airflow/lineage generation · scheduler with drift/gate alerts (webhook) · retry + **self-healing proposals** (sandbox-tested, approval-gated) · benchmarking lab · FastAPI + dashboard + MCP server + CLI · token auth.

**Partial / simplified (be honest in your report):** SQLAlchemy (MySQL/PostgreSQL) and cloud (S3/GCS/Azure via fsspec) connectors are written but **not tested here** (need drivers/credentials) · "distributed processing" = chunked CSV only (no Spark) · SHAP not wired (permutation importance used) · dashboard is vanilla JS, not React/TypeScript · SQLite instead of PostgreSQL/pgvector (memory uses Jaccard similarity, not embeddings) · own orchestrator, not LangGraph · Airflow/dbt artefacts are generated, not executed · Docker files untested in my sandbox · typo detection assumes the first letter is correct · fuzzy duplicates skipped above 5,000 rows · runs live in memory (versions/audit persist; restart ⇒ re-upload) · forecasting is Holt linear only.

**Not implemented:** drag-and-drop pipeline builder · real-time/stream and incremental ingestion · Google Sheets · database-to-database migration · PowerPoint/PDF generation (print the HTML report) · team workspaces/approval workflows · e-mail alerts · multi-language UI · Polars/XGBoost/Pandera/Great Expectations integrations · Auto-generated test datasets are internal to the benchmark lab only.

## Layout
```
agents/            15+ agents + orchestrator + base framework      intelligence/   semantic, detectors, anomaly, repair engine,
backend/           FastAPI + auth/RBAC                                              verification, simulator, digital twin, root cause,
data_connectors/   multi-format loaders (plugin registry)                           memory, privacy, analytics, NL query, benchmark lab
pipeline_engine/   codegen, lineage, execution/self-healing, scheduler, versioning
database/          SQLite store (+ legacy)   frontend/ dashboard   mcp_servers/   tests/   docker/   legacy/ (original Flask API)
agents/{profiler,cleaner,recommender}.py + main.py  = original Clean DataFrame Agent (unchanged baseline)
```
## Security notes
Uploads are type-checked and size-limited; server-side paths are restricted to `samples/` (`DATAMIND_ALLOWED_DIRS` to extend); report/dashboard output is HTML-escaped; PII downloads are masked unless the role has `unmask`; auth is off by default for local demos — set `DATAMIND_AUTH=1` and `DATAMIND_SECRET` for any shared deployment. Version snapshots use pickle: only load data stores you created.
