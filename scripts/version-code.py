#!/usr/bin/env python3
"""versionCode 的唯一来源：主 CI 与手动矩阵构建都调本脚本，同一次提交必然算出同一个号。

号 = 基数 + 提交总数 × 2

为什么不用 github.run_number：run_number 按工作流各自计数，CI 跑到 5096 时矩阵才 5005，
两个包互相降级、装不上。提交总数只跟仓库走，与「哪个工作流跑了几次」无关。

取数走 GraphQL —— 浅克隆（fetch-depth: 1）也算得出正确值，不必拉全量历史。
取不到就失败，不回落 `git rev-list --count`：浅克隆下它给出偏小的数，版本号倒退比构建失败更糟。

用法：
    python3 scripts/version-code.py           # 打印号，并写 GITHUB_ENV / GITHUB_OUTPUT
    python3 scripts/version-code.py --sha <sha> --dry-run
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    # Windows runner 的 Python 默认 cp1252，打印中文会 UnicodeEncodeError
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent

# Android 的 versionCode 是 int32；Google Play 再收紧到 2100000000
MAX_CODE = 2100000000
DEFAULT_BASE = 5000


def run(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} 失败：{(proc.stderr or proc.stdout).strip()[:400]}")
    return proc.stdout.strip()


def commit_count_via_api(repo: str, sha: str) -> int:
    owner, name = repo.split("/", 1)
    # sha / owner / name 都已由 GitHub 保证是 [A-Za-z0-9._-]，内联比走变量省掉 GraphQL 标量类型问题
    query = (
        f'{{repository(owner:"{owner}",name:"{name}")'
        f'{{object(oid:"{sha}"){{... on Commit{{history(first:1){{totalCount}}}}}}}}}}'
    )
    out = run(
        ["gh", "api", "graphql", "-f", f"query={query}",
         "--jq", ".data.repository.object.history.totalCount"]
    )
    return int(out)


def commit_count_local(sha: str) -> int:
    if run(["git", "rev-parse", "--is-shallow-repository"]) == "true":
        raise RuntimeError("浅克隆里数不准提交总数（需要 --repo 或完整历史）")
    return int(run(["git", "rev-list", "--count", sha]))


def main() -> int:
    ap = argparse.ArgumentParser(description="算 versionCode（两个构建工作流共用）")
    ap.add_argument("--sha", help="默认 GITHUB_SHA，再默认 HEAD")
    ap.add_argument("--repo", help="owner/name，默认 GITHUB_REPOSITORY")
    ap.add_argument("--base", type=int, help=f"默认 CI_VERSION_CODE_BASE，再默认 {DEFAULT_BASE}")
    ap.add_argument("--dry-run", action="store_true", help="只打印，不写 GITHUB_ENV/GITHUB_OUTPUT")
    args = ap.parse_args()

    try:
        sha = args.sha or os.environ.get("GITHUB_SHA") or run(["git", "rev-parse", "HEAD"])
        repo = args.repo or os.environ.get("GITHUB_REPOSITORY")
        base = args.base if args.base is not None else int(os.environ.get("CI_VERSION_CODE_BASE") or DEFAULT_BASE)
        count = commit_count_via_api(repo, sha) if repo else commit_count_local(sha)
    except (RuntimeError, ValueError) as exc:
        print(f"::error::算不出 versionCode：{exc}")
        return 1

    code = base + count * 2
    if code > MAX_CODE:
        print(f"::error::versionCode={code} 超过 {MAX_CODE}")
        return 1

    # stdout 只留纯数字：工作流用 CODE="$(...)" 抓它，混进中文会让整数比较直接报错
    print(f"提交总数 {count} × 2 + {base} = versionCode {code}（commit {sha[:8]}）", file=sys.stderr)
    print(code)
    if not args.dry_run:
        env_file = os.environ.get("GITHUB_ENV")
        if env_file:
            with open(env_file, "a", encoding="utf-8") as fh:
                fh.write(f"CODE={code}\n")
        out_file = os.environ.get("GITHUB_OUTPUT")
        if out_file:
            with open(out_file, "a", encoding="utf-8") as fh:
                fh.write(f"code={code}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
