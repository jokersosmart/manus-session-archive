#!/usr/bin/env python3
"""在 google-qr-sms-helper 上製造分歧，驗證 diverged 偵測與 force-reset 還原。"""
import os, subprocess, pathlib, tempfile

token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
repo = "jokersosmart/google-qr-sms-helper"
script = "/home/ubuntu/research/extracted_sync.sh"

def run(label, mode="fast-forward", force="", input_repos="google-qr-sms-helper"):
    summary = pathlib.Path(f"/home/ubuntu/research/sum_{label}.md")
    summary.write_text("")
    env = {**os.environ, "GH_TOKEN": token, "OWNER": "jokersosmart",
           "ALL_REPOS": "google-qr-sms-helper", "INPUT": input_repos,
           "MODE": mode, "FORCE": force, "GITHUB_STEP_SUMMARY": str(summary)}
    r = subprocess.run(["bash", script], capture_output=True, text=True, env=env)
    print(f"--- {label} (rc={r.returncode}) ---")
    print(r.stdout.strip())
    print()

# 1. 製造分歧
tmp = tempfile.mkdtemp()
subprocess.run(["git", "clone", "--quiet",
                f"https://x-access-token:{token}@github.com/{repo}.git", tmp], check=True)
pathlib.Path(tmp, "DIVERGENCE_TEST.md").write_text("temporary test commit\n")
subprocess.run(["git", "-C", tmp, "config", "user.email", "test@example.com"], check=True)
subprocess.run(["git", "-C", tmp, "config", "user.name", "test"], check=True)
subprocess.run(["git", "-C", tmp, "add", "."], check=True)
subprocess.run(["git", "-C", tmp, "commit", "-q", "-m", "test: temporary divergence"], check=True)
subprocess.run(["git", "-C", tmp, "push", "-q", "origin", "HEAD:main"], check=True)
print("已製造分歧（push 一個測試 commit）\n")

# 2. 偵測分歧（不帶 force）
run("diverged_no_force")

# 3. force 還原
run("force_reset", force="true")

# 4. 確認回到上游狀態
fork_sha = subprocess.run(["gh", "api", f"repos/{repo}/commits/main", "--jq", ".sha"],
                          capture_output=True, text=True).stdout.strip()
up_sha = subprocess.run(["gh", "api", "repos/havenicec/google-qr-sms-helper/commits/main", "--jq", ".sha"],
                        capture_output=True, text=True).stdout.strip()
print(f"fork main = {fork_sha[:7]}")
print(f"up   main = {up_sha[:7]}")
print("還原成功" if fork_sha == up_sha else "!!! 仍未對齊，需人工處理")
