#!/usr/bin/env python3
"""把本次 Session 的對話、工具紀錄、產出檔案組成可上傳 GitHub 的備份包。"""
import json, re, shutil, subprocess, gzip, pathlib, datetime

SRC = pathlib.Path("/home/ubuntu/.mcp/tool-results/2026-11-30_07-20-29.957372228_manus-tasks_read_task_conversation_9bab3929.txt")
ROOT = pathlib.Path("/home/ubuntu/session-archive")
TASK_ID = "uQqUYskX5BCTpAngGwQAKf"

# ---------- 脫敏 ----------
UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SIGNED_RE = re.compile(r"(https://private-[a-z0-9-]+\.manuscdn\.com/[^\s\"'?]+)\?[^\s\"']+")
SANDBOX_RE = re.compile(r"\b[a-z0-9]{20,}-[a-z0-9]{8}-[a-z0-9]{8}\.(sg2\.manus\.computer|[a-z0-9.-]*manus[a-z0-9.-]*)\b")

def scrub(text: str) -> str:
    if not isinstance(text, str):
        return text
    text = SIGNED_RE.sub(r"\1?[signed-url-redacted]", text)
    text = SANDBOX_RE.sub("[sandbox-host]", text)
    text = UUID_RE.sub("[uuid]", text)
    def _email(m):
        e = m.group(0)
        return e if e.endswith("example.com") else "[email-redacted]"
    text = EMAIL_RE.sub(_email, text)
    return text

def scrub_obj(o):
    if isinstance(o, str):
        return scrub(o)
    if isinstance(o, list):
        return [scrub_obj(x) for x in o]
    if isinstance(o, dict):
        return {k: scrub_obj(v) for k, v in o.items()}
    return o

# ---------- 讀取事件 ----------
lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
meta = json.loads(lines[0])
events = []
for ln in lines[1:]:
    ln = ln.strip()
    if not ln:
        continue
    try:
        events.append(json.loads(ln))
    except json.JSONDecodeError:
        continue

# ---------- 目錄 ----------
for d in ["conversation", "artifacts/deliverables", "artifacts/research/raw",
          "artifacts/scripts", "logs/terminal_full_output", "logs/manus", "meta"]:
    (ROOT / d).mkdir(parents=True, exist_ok=True)

# 1. 原始事件（脫敏後）
with (ROOT / "conversation/events.jsonl").open("w", encoding="utf-8") as f:
    f.write(json.dumps({"task": meta.get("task"), "task_id": TASK_ID,
                        "eventCount": len(events),
                        "note": "Redacted: emails, UUIDs, signed URLs, sandbox hosts"},
                       ensure_ascii=False) + "\n")
    for e in events:
        f.write(json.dumps(scrub_obj(e), ensure_ascii=False) + "\n")

# 2. 人可讀逐字稿
def ts(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "?"

out = [f"# 對話逐字稿：{meta.get('task')}", "",
       f"- Task ID：`{TASK_ID}`",
       f"- 事件數：{len(events)}",
       f"- 匯出時間：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
       "- 已脫敏：email、UUID、簽章 URL、沙盒主機名稱", "", "---", ""]

idx = 0
for e in events:
    t = e.get("type")
    idx += 1
    if t == "chat":
        who = "使用者" if e.get("sender") == "user" else "Manus"
        content = e.get("content") or ""
        out += [f"## #{idx} · {ts(e.get('timestamp'))} · {who}", "", content.strip(), ""]
    elif t == "toolUsed":
        tool = e.get("tool", "?")
        desc = e.get("description") or ""
        out += [f"### #{idx} · {ts(e.get('timestamp'))} · 工具：`{tool}`", "", f"{desc}", ""]
        det = e.get("detail") or {}
        term = det.get("terminal")
        if term and term.get("command"):
            cmd = term["command"]
            outp = term.get("output") or []
            outp = "\n".join(str(x) for x in outp)
            if len(outp) > 1200:
                outp = outp[:1200] + "\n…（截斷，完整內容見 events.jsonl）"
            out += ["```bash", cmd, "```", "", "```text", scrub(outp), "```", ""]
    elif t in ("statusUpdate", "fileOperationPromotion", "resourceAccessed", "planUpdate"):
        out += [f"<sub>#{idx} · {ts(e.get('timestamp'))} · {t}</sub>", ""]

(ROOT / "conversation/transcript.md").write_text("\n".join(out), encoding="utf-8")

# 3. 統計
stats = {}
for e in events:
    stats[e.get("type", "?")] = stats.get(e.get("type", "?"), 0) + 1
(ROOT / "meta/event-stats.json").write_text(
    json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

# 4. 複製產出檔案
def copy_tree(src, dst):
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    if not src.exists():
        return 0
    n = 0
    for p in src.rglob("*"):
        if p.is_file():
            target = dst / p.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            n += 1
    return n

copied = {
    "deliverables": copy_tree("/home/ubuntu/deliverables", ROOT / "artifacts/deliverables"),
    "research/raw": copy_tree("/home/ubuntu/research/raw", ROOT / "artifacts/research/raw"),
    "terminal_full_output": copy_tree("/home/ubuntu/terminal_full_output", ROOT / "logs/terminal_full_output"),
}

# 研究腳本（不含 raw 與 venv）
for p in pathlib.Path("/home/ubuntu/research").glob("*"):
    if p.is_file():
        shutil.copy2(p, ROOT / "artifacts/scripts" / p.name)
for p in pathlib.Path("/home/ubuntu").glob("*.sh"):
    shutil.copy2(p, ROOT / "artifacts/scripts" / p.name)

# 5. 大型 tree 檔壓縮
for name in ["tree_t3code.txt", "tree_orca.txt"]:
    src = pathlib.Path("/home/ubuntu/research") / name
    if src.exists():
        with gzip.open(ROOT / "artifacts/research" / f"{name}.gz", "wb") as f:
            f.write(src.read_bytes())

# 6. 日誌
for p in pathlib.Path("/home/ubuntu/.logs").rglob("*.log"):
    dst = ROOT / "logs/manus" / p.name
    shutil.copy2(p, dst)
if pathlib.Path("/home/ubuntu/.bash_history").exists():
    shutil.copy2("/home/ubuntu/.bash_history", ROOT / "logs/bash_history.txt")

print("copied:", copied)
print("transcript bytes:", (ROOT / "conversation/transcript.md").stat().st_size)
print("events bytes:", (ROOT / "conversation/events.jsonl").stat().st_size)
