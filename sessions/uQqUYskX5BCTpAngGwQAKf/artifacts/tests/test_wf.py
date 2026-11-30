#!/usr/bin/env python3
import os, subprocess, pathlib, yaml, sys

ROOT = pathlib.Path("/home/ubuntu/deliverables")
WF = ROOT / "02-sync-forks.yml"
script_path = pathlib.Path("/home/ubuntu/research/extracted_sync.sh")

d = yaml.safe_load(WF.read_text())
script = d["jobs"]["sync"]["steps"][0]["run"]
script_path.write_text(script)

token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()

def run(label, input_repos="", mode="report-only", force=""):
    summary = pathlib.Path(f"/home/ubuntu/research/summary_{label}.md")
    summary.write_text("")
    env = {
        **os.environ,
        "GH_TOKEN": token,
        "OWNER": "jokersosmart",
        "ALL_REPOS": "t3code VIctory Claude-BugHunter orca ARTEX rea xcl dsh-our-free-model-backup firecrawl google-qr-sms-helper",
        "INPUT": input_repos,
        "MODE": mode,
        "FORCE": force,
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    r = subprocess.run(["bash", str(script_path)], capture_output=True, text=True, env=env)
    print(f"\n===== {label} | mode={mode} input={input_repos!r} force={force!r} rc={r.returncode} =====")
    print(r.stdout.strip()[-1500:])
    if r.stderr.strip():
        print("STDERR:", r.stderr.strip()[-500:])
    print("--- summary ---")
    print(summary.read_text().strip())

run("report_all", mode="report-only")
run("ff_all", mode="fast-forward")
run("filter", input_repos="orca,firecrawl", mode="report-only")
