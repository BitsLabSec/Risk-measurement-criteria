#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C2 用：报告写的受审 commit 不在公开仓库时，找出公开仓库里与受审版本对应的 commit。

两种依据，按可信度从高到低：

  by-hash     报告列出了受审文件的哈希（例如 MoveBit 的 Files in Scope 表给出每个文件的 SHA-1）。
              逐个和公开仓库全部历史版本比对，找出「所有文件同时一致」的 commit。依据来自审计方，最可靠。
  by-package  报告或项目方说明给出了链上包版本（例如 audits/README 写「lending_core v22」）。
              找出公开仓库里 published-at 等于这个包 ID 的 commit 区间，并检查区间内范围文件有没有改动。
              依据来自项目方，登记时要在 gaps.json 写明（不阻断）。

用法：
  python3 audit_source.py by-hash <仓库目录> <哈希表.json>
      哈希表：{"受审文件路径": "40 位 SHA-1", ...}，按报告的表格逐行抄写（PDF 里哈希常被拆成两段，拼起来再填）。
      同时按两种算法比对：文件内容的 SHA-1（shasum）和 git blob 哈希。
  python3 audit_source.py by-package <仓库目录> <包ID> [<包ID> ...] --package-dir <包目录> [--paths <范围目录> ...]
      列出每个包 ID 出现在 <包目录> 的 Published.toml、Move.toml、Move.mainnet.toml 的 published-at 里的 commit 区间；
      只看这个包自己的配置文件（别的包的 Move.toml 也可能写着同一个地址）。包改过目录名时，--package-dir 可以写多个。
      --paths 给出范围目录（默认整个仓库），检查区间内这些文件有没有改动。

输出最后一行是可以写进 scope_evidence 的说明。只读仓库，不改动任何文件。
"""
import hashlib
import json
import re
import subprocess
import sys


def git(repo, *args):
    return subprocess.run(["git", "-C", repo] + list(args), capture_output=True).stdout


def commits(repo):
    """从新到旧：[(短 commit, 日期)]"""
    out = git(repo, "log", "--format=%h %ad", "--date=short").decode().split("\n")
    return [tuple(x.split()) for x in out if x.strip()]


def by_hash(repo, table_path):
    want = {p: h.lower().replace("ﬀ", "ff").strip() for p, h in json.load(open(table_path, encoding="utf-8")).items()}
    bad = {p: h for p, h in want.items() if not re.fullmatch(r"[0-9a-f]{40}", h)}
    if bad:
        raise SystemExit("这些哈希不是 40 位十六进制，回报告核对拼接：%s" % bad)
    order = commits(repo)
    seen_blob = {}
    hits = {p: [] for p in want}
    for c, _ in order:
        for path in git(repo, "ls-tree", "-r", "--name-only", c).decode().split("\n"):
            if not path:
                continue
            blob = git(repo, "rev-parse", "%s:%s" % (c, path)).decode().strip()
            if blob not in seen_blob:
                seen_blob[blob] = hashlib.sha1(git(repo, "cat-file", "blob", blob)).hexdigest()
            for p, h in want.items():
                if h in (blob, seen_blob[blob]):
                    hits[p].append((c, path))
    common = None
    print("逐个文件：")
    for p, hs in hits.items():
        cs = [c for c, _ in hs]
        renamed = sorted({path for _, path in hs if path != p})
        print("  %-48s %s%s" % (p, ("%d 个 commit 一致（%s … %s）" % (len(cs), cs[-1], cs[0])) if cs else "公开历史里没有一致的版本",
                                 ("；改名为 " + "、".join(renamed)) if renamed else ""))
        if cs:
            common = set(cs) if common is None else common & set(cs)
    found = [c for c, _ in order if common and c in common]
    missing = [p for p, hs in hits.items() if not hs]
    print()
    if found and not missing:
        full = git(repo, "rev-parse", found[-1]).decode().strip()
        print("全部 %d 个文件同时一致的 commit：%s" % (len(want), "、".join(found)))
        print("说明：报告 Files in Scope 的 %d 个文件哈希与公开仓库 %s 逐个一致（%s 起不变），受审版本登记为 %s" % (
            len(want), found[-1], found[-1], full))
    elif found:
        print("部分文件一致：%s 可对应 %s；%s 在公开历史里找不到。" % (
            len(want) - len(missing), "、".join(found[:3]), "、".join(missing)))
        print("说明：只有部分受审文件能在公开仓库找到同内容版本，这份报告按 unavailable 登记，在 gaps.json 写明（不阻断）")
    else:
        print("说明：受审文件在公开仓库找不到同内容版本，这份报告按 unavailable 登记，在 gaps.json 写明（不阻断）")


PUB_FILES = ("Published.toml", "Move.toml", "Move.mainnet.toml")


def by_package(repo, ids, paths, pkg_dirs):
    ids = [i.lower() for i in ids]
    order = commits(repo)
    rows = {i: [] for i in ids}
    for c, d in order:
        files = [f for f in git(repo, "ls-tree", "-r", "--name-only", c).decode().split("\n")
                 if f.split("/")[-1] in PUB_FILES and "/".join(f.split("/")[:-1]) in pkg_dirs]
        text = b"\n".join(git(repo, "show", "%s:%s" % (c, f)) for f in files).decode("utf-8", "replace").lower()
        for i in ids:
            if re.search(r'published-at\s*=\s*"%s"' % re.escape(i), text):
                rows[i].append((c, d))
    spec = paths or ["."]
    for i in ids:
        rs = rows[i]
        if not rs:
            print("%s：公开仓库任何 commit 的 published-at 都不是它（这个版本的源码不在公开仓库）" % i)
            continue
        newest, oldest = rs[0][0], rs[-1][0]
        changed = git(repo, "diff", "--stat", oldest, newest, "--", *spec).decode().strip()
        print("%s：出现在 %d 个 commit（%s %s … %s %s）" % (i, len(rs), oldest, rs[-1][1], newest, rs[0][1]))
        if changed:
            full = git(repo, "rev-parse", oldest).decode().strip()
            print("  区间内范围文件有改动（%s），不能唯一确定。" % changed.split("\n")[-1].strip())
            print("  最早写入这个 published-at 的是 %s，通常就是发布时的源码：用它，再用 P2 的 bytecode-compare 或查看区间内的改动确认，并写明理由" % full)
        else:
            full = git(repo, "rev-parse", oldest).decode().strip()
            print("  区间内范围文件没有改动，受审版本可登记为 %s" % full)
            print("说明：%s 对应包 %s（published-at 见 %s 的 Published.toml／Move.toml），区间 %s–%s 内源码无改动；包版本的依据是项目方说明，已在 gaps.json 登记" % (
                full[:7], i, oldest, oldest, newest))


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        raise SystemExit(__doc__)
    if a[0] == "by-hash":
        by_hash(a[1], a[2])
    elif a[0] == "by-package":
        rest, opts, key = [], {"--paths": [], "--package-dir": []}, None
        for x in a[2:]:
            if x in opts:
                key = x
            elif key:
                opts[key].append(x.rstrip("/"))
            else:
                rest.append(x)
        if not opts["--package-dir"]:
            raise SystemExit("by-package 要写 --package-dir <包目录>，例如 lending_core")
        by_package(a[1], rest, opts["--paths"], opts["--package-dir"])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
