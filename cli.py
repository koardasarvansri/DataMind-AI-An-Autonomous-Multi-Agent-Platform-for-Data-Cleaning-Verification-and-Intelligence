"""DataMind CLI:  python cli.py analyze samples/employees.csv --apply-safe --out output/"""
import argparse
import os

from agents.orchestrator import DataMindOrchestrator


def main():
    ap = argparse.ArgumentParser(description="DataMind AI — autonomous data engineering platform")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="diagnose a dataset and optionally apply repairs")
    a.add_argument("file")
    a.add_argument("--apply-safe", action="store_true", help="apply only low-risk, high-confidence verified repairs")
    a.add_argument("--yes", action="store_true", help="apply all non-blocked proposals (high-risk ones still need --confirm-high-risk)")
    a.add_argument("--confirm-high-risk", action="store_true")
    a.add_argument("--out", default="output")
    sub.add_parser("serve", help="start the API + dashboard on :8000")
    b = sub.add_parser("benchmark", help="run the benchmarking lab")
    b.add_argument("--rows", type=int, default=300)
    b.add_argument("--trials", type=int, default=2)
    args = ap.parse_args()
    if args.cmd == "serve":
        import uvicorn
        uvicorn.run("backend.api:app", host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")))
        return
    if args.cmd == "benchmark":
        from intelligence.benchmark_lab import run_benchmark
        print(run_benchmark(args.rows, args.trials)["markdown"])
        return
    o = DataMindOrchestrator()
    run = o.analyze(source=args.file, name=os.path.splitext(os.path.basename(args.file))[0], filename=os.path.basename(args.file))
    c = run.ctx
    print(f"\nTrust Score: {c['quality']['trust_score']} ({c['quality']['grade']})  |  {len(c['issues'])} issue group(s), {len(c['anomalies'])} anomaly(ies), {len(c['proposals'])} proposal(s)\n")
    for p in c["proposals"]:
        print(f"  [{p['id']}] {p['description']}\n        confidence {p['confidence']} · risk {p['risk']} · verification {p['verification']['verdict']}\n        why: {'; '.join(map(str, p['evidence'][:2]))}")
    ids = []
    if args.apply_safe:
        ids = [p["id"] for p in c["proposals"] if p["auto_approvable"] and not p["blocked"]]
    elif args.yes:
        ids = [p["id"] for p in c["proposals"] if not p["blocked"]]
    if ids:
        r = o.approve(run, ids, [], ids if args.confirm_high_risk else [], actor="cli")
        print(f"\nApplied {r['applied']}; Trust {r['trust_before']} → {r['trust_after']}")
        for s in r["skipped"]:
            print(f"  skipped {s['id']}: {s['reason']}")
        os.makedirs(args.out, exist_ok=True)
        print("Cleaned CSV:", o.export_csv(run, os.path.join(args.out, "cleaned.csv")))
        with open(os.path.join(args.out, "report.html"), "w", encoding="utf-8") as f:
            f.write(run.ctx["report_html"])
        with open(os.path.join(args.out, "pipeline.py"), "w", encoding="utf-8") as f:
            f.write(run.ctx["pipeline"]["python"])
        print(f"Report + reusable pipeline written to {args.out}/")
    else:
        print("\nNothing applied (use --apply-safe or --yes).")


if __name__ == "__main__":
    main()
