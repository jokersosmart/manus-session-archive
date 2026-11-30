#!/usr/bin/env python3
"""1) 驗證 ahead 分類；2) 用與 force 相同的 git 序列還原 fork；3) 驗證回到 identical。"""
import os, subprocess, pathlib, tempfile, yaml

token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
repo = "jokersosmart/google-qr-sms-helper"
parent = "havenicec/google-qr-sms-helper"

# 重新抽出最新腳本
d = yaml.safe_load(open("/home/ubuntu/deliverables/02-sync-forks.yml"))
script = pathlib.Path("/home/ubuntu/research/extracted_sync.sh")
script.write_text(d["jobs"]["sync"]["steps"][0]["run"])

def run(label, mode="fast-forward", force=""):
    summary = pathlib.Path(f"/home/ubuntu/research/sum_{label}.md")
    summary.write_text("")
    env = {**os.environ, "GH_TOKEN": token, "OWNER": "jokersosmart",
           "ALL_REPOS": "google-qr-sms-helper", "INPUT": "google-qr-sms-helper",
           "MODE": mode, "FORCE": force, "GITHUB_STEP_SUMMARY": str(summary)}
    r = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=env)
    print(f"--- {label} (rc={r.returncode}) ---")
    print(r.stdout.strip() or r.stderr.strip()[-300:])
    print()

run("ahead_check")

# 用與 workflow force 分支完全相同的 git 序列還原
tmp = tempfile.mkdtemp()
subprocess.run(["git", "clone", "--quiet",
                f"https://x-access-token:{token}@github.com/{repo}.git", tmp], check=True)
subprocess.run(["git", "-C", tmp, "remote", "add", "upstream", f"https://github.com/{parent}.git"], check=True)
subprocess.run(["git", "-C", tmp, "fetch", "--quiet", "upstream", "main"], check=True)
subprocess.run(["git", "-C", tmp, "checkout", "--quiet", "main"], check=True)
subprocess.run(["git", "-C", tmp, "reset", "--hard", "upstream/main"], check=True)
p = subprocess.run(["git", "-C", tmp, "push", "--quiet", "--force-with-lease", "origin", "main"],
                   capture_output=True, text=True)
print(f"force-push rc={p.returncode} {p.stderr.strip()[:200]}")
print("已用 force 序列還原 fork\n")

run("after_reset")
