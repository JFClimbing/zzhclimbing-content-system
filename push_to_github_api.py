# -*- coding: utf-8 -*-
"""把本地新文件推到 GitHub repo 的 main（GitHub REST API，不依赖 git 二进制）。

用法：
    set GH_TOKEN=github_pat_xxx
    python push_to_github_api.py                # 只推新增文件（本地有、远端没有）
    python push_to_github_api.py --dry          # 只打印会推哪些
    python push_to_github_api.py --all          # 已存在文件也强制更新（内容变化时用）

配置：REPO_DIR（默认脚本所在目录）、OWNER/REPO。
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_DIR = os.environ.get("REPO_DIR") or os.path.dirname(os.path.abspath(__file__))
OWNER = "JFClimbing"
REPO = "zzhclimbing-content-system"
BRANCH = "main"

# 永远不传的东西（凭证 / 缓存 / 大文件）
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", ".claude", ".idea", ".vscode",
             ".auth", ".auth-xhs", ".auth-edge", ".cheat-cache", ".debug"}
SKIP_FILES = {"AGENTS.local.md", ".cheat-secrets.json", "config.json"}
SKIP_SUFFIX = (".pyc", ".log", ".tmp", ".swp", ".swo")


def api(path, token, method="GET", payload=None):
    url = "https://api.github.com" + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "zzhclimbing-push-api")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body[:400]}


def iter_files():
    for dp, dn, fn in os.walk(REPO_DIR):
        dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith(".auth")]
        for f in fn:
            if f in SKIP_FILES or f.startswith(".auth") or f.endswith(SKIP_SUFFIX):
                continue
            p = os.path.join(dp, f)
            yield os.path.relpath(p, REPO_DIR).replace("\\", "/"), p


def main():
    dry = "--dry" in sys.argv
    push_all = "--all" in sys.argv
    token = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    if not token:
        print("请先设置环境变量 GH_TOKEN")
        return 2

    code, ref = api(f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}", token)
    if code != 200:
        print(f"取分支失败 HTTP {code}: {ref}")
        return 3
    head_sha = ref["object"]["sha"]
    code, head = api(f"/repos/{OWNER}/{REPO}/git/commits/{head_sha}", token)
    if code != 200:
        print(f"取 commit 失败 HTTP {code}: {head}")
        return 4
    base_tree = head["tree"]["sha"]
    code, tree = api(f"/repos/{OWNER}/{REPO}/git/trees/{base_tree}?recursive=1", token)
    remote = {x["path"]: x.get("sha", "") for x in tree.get("tree", []) if x.get("type") == "blob"}

    todo = []
    for rel, p in iter_files():
        if push_all or rel not in remote:
            todo.append(rel)
    todo.sort()
    print(f"将推送 {len(todo)} 个文件：")
    for rel in todo:
        print("   ", rel)
    if dry or not todo:
        return 0

    entries = []
    for rel in todo:
        data = open(os.path.join(REPO_DIR, rel), "rb").read()
        code, blob = api(f"/repos/{OWNER}/{REPO}/git/blobs", token, "POST",
                         {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"})
        if code not in (200, 201):
            print(f"上传 blob 失败 {rel}: {code} {blob}")
            return 5
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})

    msg = os.environ.get("COMMIT_MSG") or "更新运营数据与复盘报告"
    code, new_tree = api(f"/repos/{OWNER}/{REPO}/git/trees", token, "POST",
                         {"base_tree": base_tree, "tree": entries})
    if code not in (200, 201):
        print(f"建 tree 失败: {code} {new_tree}")
        return 6
    code, commit = api(f"/repos/{OWNER}/{REPO}/git/commits", token, "POST",
                       {"message": msg, "tree": new_tree["sha"], "parents": [head_sha]})
    if code not in (200, 201):
        print(f"建 commit 失败: {code} {commit}")
        return 7
    code, upd = api(f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", token, "PATCH",
                    {"sha": commit["sha"], "force": False})
    if code != 200:
        print(f"更新 ref 失败: {code} {upd}")
        return 8
    print("ok，新 commit:", commit["sha"][:10])
    print("https://github.com/%s/%s/commit/%s" % (OWNER, REPO, commit["sha"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
