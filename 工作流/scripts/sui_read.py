#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sui 链上读取工具（基于 Sui GraphQL，公共 JSON-RPC 已停用）。

每次读取都把查询和完整响应存到 <评估目录>/证据/raw/<名字>.json，
并打印可以直接填进 evidence 的引用：file:证据/raw/<名字>.json

用法（<目录> 是评估目录，--at 是快照检查点号）：
  python3 sui_read.py <目录> checkpoint                                  最新检查点（定快照用）
  python3 sui_read.py <目录> object <对象ID> --at <检查点> [--name 名字]   读对象：持有人、类型、全部字段
  python3 sui_read.py <目录> table <表或对象ID> --at <检查点> [--name 名字] 读表或动态字段的全部条目（表不是对象，不能用 object 读）
  python3 sui_read.py <目录> by-type <完整类型> --at <检查点> [--name 名字] 按类型找对象（用于找权限凭证），类型写定义它的包 ID
  python3 sui_read.py <目录> package <原始包ID> [--at <检查点>] [--name 名字]
                                          包的全部版本和发布检查点；写 --at 时标出快照时的当前版本和快照后发布的版本
  python3 sui_read.py <目录> bytecode-compare <源码包目录> --package <包ID> --version <版本> [--at <检查点>] [--name 名字]
                                          P2 用：编译本地源码，和链上指定版本逐模块比对字节码，差异模块再比反汇编；
                                          同时列出同一包家族里比它新的版本（快照后升级会提示）
  python3 sui_read.py <目录> msig <地址> [--name 名字]                    定向读该地址发出的最近一笔交易，解出多签成员和门限
  python3 sui_read.py <目录> usertx <对象ID> --at <检查点> --pkg <包ID> [--name 名字]
                                          P1 用：在快照前碰过这个对象的最近 25 笔交易里，找一笔直接调用了 <包ID> 的真实交易
  python3 sui_read.py <目录> clmm-due <池对象ID> --at <检查点> [--name 名字]
                                          DX-F1.1 用：读池子和整张 tick 表，按专项公式重建全部头寸的本金应得（目前支持 Cetus CLMM 的对象布局）

不扫描历史交易：msig 只读一笔交易；usertx 只看最近 25 笔的调用目标；by-type 只按凭证类型查询，不枚举用户；
clmm-due 只读一张 tick 表，不逐个读头寸。
"""
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

ENDPOINT = os.environ.get("SUI_GRAPHQL", "https://graphql.mainnet.sui.io/graphql")

Q_OBJECT = """query($a:SuiAddress!,$c:UInt53){ object(address:$a, atCheckpoint:$c){ address version
  owner{ __typename ... on AddressOwner{ address{ address } } ... on ObjectOwner{ address{ address } } }
  asMoveObject{ contents{ type{ repr } json } } } }"""
Q_TABLE = """query($a:SuiAddress!,$c:UInt53,$after:String){ address(address:$a, atCheckpoint:$c){
  dynamicFields(first:50, after:$after){ pageInfo{ hasNextPage endCursor }
  nodes{ name{ json type{ repr } } value{ __typename ... on MoveValue{ json type{ repr } } ... on MoveObject{ address contents{ json type{ repr } } } } } } } }"""
Q_BYTYPE = """query($t:String!,$c:UInt53!){ checkpoint(sequenceNumber:$c){ query{ objects(filter:{type:$t}, first:50){
  nodes{ address version owner{ __typename ... on AddressOwner{ address{ address } } ... on ObjectOwner{ address{ address } } } } } } } }"""
Q_PACKAGE = """query($a:SuiAddress!){ packageVersions(address:$a, first:50){ nodes{ address version previousTransaction{ digest effects{ timestamp checkpoint{ sequenceNumber } } } } } }"""
# 必须同时写 address 和 version：只写 address 时，GraphQL 会解析到同一包家族的最新版本，比对对象就错了
Q_PKG_MODULES = """query($a:SuiAddress!,$v:UInt53!,$after:String){ package(address:$a, version:$v){ address version
  previousTransaction{ digest effects{ timestamp checkpoint{ sequenceNumber } } }
  modules(first:50, after:$after){ pageInfo{ hasNextPage endCursor } nodes{ name bytes } } } }"""
Q_PKG_FAMILY = """query($a:SuiAddress!){ packageVersions(address:$a, first:50){ nodes{ address version
  previousTransaction{ digest effects{ timestamp checkpoint{ sequenceNumber } } } } } }"""
Q_USERTX = """query($o:SuiAddress!,$c:UInt53!){ transactions(filter:{affectedObject:$o, beforeCheckpoint:$c}, last:25){ nodes{ digest
  sender{ address } effects{ checkpoint{ sequenceNumber } timestamp }
  kind{ __typename ... on ProgrammableTransaction{ commands(first:50){ nodes{ __typename ... on MoveCallCommand{ function{ module{ package{ address } name } name } } } } } } } } }"""
Q_LASTTX = """query($a:SuiAddress!){ transactions(filter:{sentAddress:$a}, last:1){ nodes{ digest signatures{ signatureBytes }
  effects{ timestamp checkpoint{ sequenceNumber } } } } }"""


def gql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json"})
    out = json.load(urllib.request.urlopen(req, timeout=60))
    if out.get("errors"):
        raise SystemExit("GraphQL 报错：%s" % json.dumps(out["errors"], ensure_ascii=False)[:500])
    return out["data"]


def save(d, name, query, variables, data):
    raw = os.path.join(d, "证据", "raw")
    os.makedirs(raw, exist_ok=True)
    with open(os.path.join(raw, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"endpoint": ENDPOINT, "query": query, "variables": variables, "response": {"data": data}},
                  f, ensure_ascii=False, indent=1)
    return "file:证据/raw/%s.json" % name


def _disasm(mv_path, workdir):
    """在包目录之外运行反汇编，否则 sui 会尝试编译所在的包。"""
    r = subprocess.run(["sui", "move", "disassemble", mv_path], cwd=workdir, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def bytecode_compare(d, src, pkg, version, at, name, env="mainnet"):
    """P2 rebuild_and_compare：本地编译结果 vs 链上指定版本，逐模块分三类：逐字节一致／只差导入顺序／不一致。"""
    mods, after, info = {}, None, None
    while True:
        data = gql(Q_PKG_MODULES, {"a": pkg, "v": version, "after": after})
        info = data["package"]
        if info is None:
            raise SystemExit("读不到 %s 的第 %d 版" % (pkg, version))
        for n in info["modules"]["nodes"]:
            mods[n["name"]] = n["bytes"]
        if not info["modules"]["pageInfo"]["hasNextPage"]:
            break
        after = info["modules"]["pageInfo"]["endCursor"]
    if info["address"].lower() != pkg.lower():
        raise SystemExit("GraphQL 返回的是 %s，不是 %s：版本号和包 ID 对不上，先用 package 命令核对" % (info["address"], pkg))
    family = gql(Q_PKG_FAMILY, {"a": pkg})["packageVersions"]["nodes"]
    ver = subprocess.run(["sui", "--version"], capture_output=True, text=True).stdout.strip()
    work = tempfile.mkdtemp(prefix="bytecode-compare-")
    # 要在包目录里编译，并指定 --build-env mainnet：不指定时 sui 按本机当前环境解析系统依赖，框架版本会不对
    build = subprocess.run(["sui", "move", "build", "--silence-warnings", "--build-env", env, "--install-dir", work],
                           cwd=os.path.abspath(src), capture_output=True, text=True)
    pkg_name = None
    bdir = os.path.join(work, "build")
    if os.path.isdir(bdir):
        for x in os.listdir(bdir):
            if os.path.isdir(os.path.join(bdir, x, "bytecode_modules")) and os.path.exists(os.path.join(bdir, x, "BuildInfo.yaml")):
                pkg_name = x
    if build.returncode != 0 or not pkg_name:
        raise SystemExit("本地编译失败：\n%s" % (build.stderr or build.stdout)[-2000:])
    local_dir = os.path.join(bdir, pkg_name, "bytecode_modules")
    rows, diffs = [], []
    for m in sorted(set(mods) | {f[:-3] for f in os.listdir(local_dir) if f.endswith(".mv")}):
        lp = os.path.join(local_dir, m + ".mv")
        if m not in mods or not os.path.exists(lp):
            rows.append((m, "missing", "链上有、本地没有" if m in mods else "本地有、链上没有"))
            continue
        on, loc = base64.b64decode(mods[m]), open(lp, "rb").read()
        if on == loc:
            rows.append((m, "identical", ""))
            continue
        op = os.path.join(work, "onchain-%s.mv" % m)
        open(op, "wb").write(on)
        a_txt, b_txt = _disasm(op, work), _disasm(lp, work)
        if a_txt is None or b_txt is None:
            rows.append((m, "different", "反汇编失败"))
            continue
        a_lines, b_lines = a_txt.splitlines(), b_txt.splitlines()
        uses = lambda ls: sorted(l for l in ls if l.startswith("use "))  # noqa: E731
        body = lambda ls: [l for l in ls if not l.startswith("use ")]  # noqa: E731
        if uses(a_lines) == uses(b_lines) and body(a_lines) == body(b_lines):
            rows.append((m, "import_order_only", "反汇编只有 use 声明（模块句柄表）顺序不同"))
        else:
            rows.append((m, "different", "反汇编有实质差异"))
            import difflib
            diffs.append("## %s\n" % m + "\n".join(difflib.unified_diff(a_lines, b_lines, "链上", "本地", lineterm="", n=1)))
    newer = [x for x in family if int(x["version"]) > version]
    out = {"command": "cmd:python3 工作流/scripts/sui_read.py <目录> bytecode-compare %s --package %s --version %d" % (src, pkg, version),
           "compiler": ver, "package": info["address"], "version": info["version"],
           "published": info["previousTransaction"], "modules": [{"module": r[0], "result": r[1], "note": r[2]} for r in rows],
           "newer_versions": newer, "onchain_bytes": mods}
    raw = os.path.join(d, "证据", "raw")
    os.makedirs(raw, exist_ok=True)
    with open(os.path.join(raw, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    if diffs:
        with open(os.path.join(raw, name + "-diff.txt"), "w", encoding="utf-8") as f:
            f.write("\n\n".join(diffs))
    count = {}
    for r in rows:
        count[r[1]] = count.get(r[1], 0) + 1
    print("编译器：%s；链上 %s 第 %s 版，共 %d 个模块" % (ver, info["address"], info["version"], len(mods)))
    for r in rows:
        if r[1] != "identical":
            print("  %-24s %s %s" % (r[0], r[1], r[2]))
    print("统计：%s" % json.dumps(count, ensure_ascii=False))
    bad = count.get("different", 0) + count.get("missing", 0)
    print("结论：verify_result 填 %s" % ("mismatch（差异见 %s-diff.txt）" % name if bad else "match"))
    for x in newer:
        eff = (x.get("previousTransaction") or {}).get("effects") or {}
        cp = int((eff.get("checkpoint") or {}).get("sequenceNumber", 0))
        when = "快照之后" if at is not None and cp > at else ("快照之前" if at is not None else "")
        print("注意：同一包家族有更新的第 %s 版 %s，发布于 %s（检查点 %s）%s" % (x["version"], x["address"], eff.get("timestamp"), cp, when))
        if at is not None and cp <= at:
            print("  快照时生产已是更新的版本：回 P1 核对 actual_code")
        elif at is not None:
            print("  结果只代表快照时点；在 gaps.json 登记「快照后已升级」（step P1，不阻断）")
    return "file:证据/raw/%s.json" % name


def _uleb(b, i):
    r = s = 0
    while True:
        x = b[i]
        i += 1
        r |= (x & 0x7F) << s
        s += 7
        if x < 0x80:
            return r, i


SCHEMES = {0: "ed25519", 1: "secp256k1", 2: "secp256r1", 3: "zklogin", 4: "passkey"}


def decode_multisig(sig_b64):
    """解析 Sui MultiSig 签名，返回成员地址、权重、门限，以及由公钥推回的多签地址。"""
    b = base64.b64decode(sig_b64)
    if b[0] != 3:
        return None
    i = 1
    n, i = _uleb(b, i)
    for _ in range(n):
        v = b[i]
        i += 1
        if v in (0, 1, 2):
            i += 64
        else:
            ln, i = _uleb(b, i)
            i += ln
    i += 2  # bitmap
    m, i = _uleb(b, i)
    members, raw = [], b""
    for _ in range(m):
        f = b[i]
        i += 1
        if f == 0:
            pk = b[i:i + 32]
            i += 32
        elif f in (1, 2, 4):
            pk = b[i:i + 33]
            i += 33
        else:
            ln, i = _uleb(b, i)
            pk = b[i:i + ln]
            i += ln
        w = b[i]
        i += 1
        members.append({"scheme": SCHEMES.get(f, str(f)), "address": "0x" + hashlib.blake2b(bytes([f]) + pk, digest_size=32).hexdigest(),
                        "weight": w})
        raw += bytes([f]) + pk + bytes([w])
    thr = int.from_bytes(b[i:i + 2], "little")
    derived = "0x" + hashlib.blake2b(bytes([3]) + thr.to_bytes(2, "little") + raw, digest_size=32).hexdigest()
    return {"threshold": thr, "members": members, "derived_address": derived}


Q64 = 1 << 64


def _signed(bits, width):
    b = int(bits)
    return b - (1 << width) if b >= 1 << (width - 1) else b


def read_table(d, table_id, at, name):
    nodes, after = [], None
    while True:
        v = {"a": table_id, "c": at, "after": after}
        data = gql(Q_TABLE, v)
        df = data["address"]["dynamicFields"]
        nodes += df["nodes"]
        if not df["pageInfo"]["hasNextPage"]:
            break
        after = df["pageInfo"]["endCursor"]
    ref = save(d, name, Q_TABLE, {"a": table_id, "c": at}, {"address": {"dynamicFields": {"nodes": nodes}}})
    return nodes, ref


def clmm_due(pool, tick_nodes):
    """按 DEX 专项 DX-F1.1：用 tick 表重建各相邻区间的流动性，逐区间算出本金应得后相加（Cetus CLMM 布局）。"""
    ticks = sorted((_signed(n["value"]["json"]["value"]["index"]["bits"], 32), int(n["value"]["json"]["value"]["sqrt_price"]),
                    _signed(n["value"]["json"]["value"]["liquidity_net"]["bits"], 128)) for n in tick_nodes)
    cur = int(pool["current_sqrt_price"])
    L, due_a, due_b, l_cur = 0, 0, 0, 0
    for (_, s0, net), (_, s1, _) in zip(ticks, ticks[1:]):
        L += net
        if L < 0:
            return {"rebuild_ok": False, "problem": "重建出负流动性，tick 表不完整"}
        if s0 <= cur < s1:
            l_cur = L
        if L == 0:
            continue
        S = min(max(cur, s0), s1)
        due_a += L * Q64 * (s1 - S) // (S * s1)
        due_b += L * (S - s0) // Q64
    L += ticks[-1][2] if ticks else 0
    ok = l_cur == int(pool["liquidity"]) and L == 0
    return {"ticks": len(ticks), "due_a": str(due_a), "due_b": str(due_b),
            "balance_a": str(pool["coin_a"]), "balance_b": str(pool["coin_b"]),
            "reserved_a": str(pool["fee_protocol_coin_a"]), "reserved_b": str(pool["fee_protocol_coin_b"]),
            "liquidity_rebuilt": str(l_cur), "liquidity_recorded": str(pool["liquidity"]), "rebuild_ok": ok,
            "problem": None if ok else "重建出的当前流动性和池子记录的不一致，或最后一个 tick 之后流动性不为 0：tick 表没读全"}


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    d, cmd = a[0], a[1]
    opt = lambda k: a[a.index(k) + 1] if k in a else None  # noqa: E731
    at = int(opt("--at")) if opt("--at") else None
    name = opt("--name")
    if cmd == "checkpoint":
        q = "{ checkpoint { sequenceNumber digest timestamp } }"
        data = gql(q, {})
        ref = save(d, name or "snapshot", q, {}, data)
        print(json.dumps(data["checkpoint"], ensure_ascii=False))
    elif cmd == "object":
        v = {"a": a[2], "c": at}
        data = gql(Q_OBJECT, v)
        ref = save(d, name or "object-" + a[2][:10], Q_OBJECT, v, data)
        print(json.dumps(data["object"], ensure_ascii=False, indent=1)[:3000])
        if data["object"] is None:
            print("读不到对象。如果这是表（Table）或动态字段的 ID，改用 table 命令。")
    elif cmd == "table":
        nodes, after = [], None
        while True:
            v = {"a": a[2], "c": at, "after": after}
            data = gql(Q_TABLE, v)
            df = data["address"]["dynamicFields"]
            nodes += df["nodes"]
            if not df["pageInfo"]["hasNextPage"]:
                break
            after = df["pageInfo"]["endCursor"]
        ref = save(d, name or "table-" + a[2][:10], Q_TABLE, {"a": a[2], "c": at}, {"address": {"dynamicFields": {"nodes": nodes}}})
        print("共 %d 个条目（一次读取，算 1 个取证目标）" % len(nodes))
    elif cmd == "by-type":
        v = {"t": a[2], "c": at}
        data = gql(Q_BYTYPE, v)
        ref = save(d, name or "bytype-" + a[2].split("::")[-1], Q_BYTYPE, v, data)
        for x in data["checkpoint"]["query"]["objects"]["nodes"]:
            o = x["owner"]
            print(x["address"], o.get("__typename"), (o.get("address") or {}).get("address", ""))
    elif cmd == "package":
        v = {"a": a[2]}
        data = gql(Q_PACKAGE, v)
        ref = save(d, name or "package-" + a[2][:10], Q_PACKAGE, v, data)
        current = None
        for x in data["packageVersions"]["nodes"]:
            eff = (x.get("previousTransaction") or {}).get("effects") or {}
            cp = int((eff.get("checkpoint") or {}).get("sequenceNumber", 0))
            after = at is not None and cp > at
            if not after:
                current = x
            print(x["version"], x["address"], eff.get("timestamp", ""), "检查点 %d" % cp, "← 快照之后发布" if after else "")
        if at is not None and current:
            print("快照时的当前版本：%s %s（列表是查询当时的全部版本，不是快照时的）" % (current["version"], current["address"]))
            if current is not data["packageVersions"]["nodes"][-1]:
                print("注意：快照后又发布了新版本。P1 按快照时的版本填；在 gaps.json 登记「快照后已升级」（step P1，不阻断）")
    elif cmd == "msig":
        v = {"a": a[2]}
        data = gql(Q_LASTTX, v)
        nodes = data["transactions"]["nodes"]
        if not nodes:
            raise SystemExit("这个地址没有发出过交易，解不出成员：按单签登记，并在 gaps.json 登记")
        res = decode_multisig(nodes[0]["signatures"][0]["signatureBytes"])
        if res is None:
            print("最近一笔交易不是多签签名：这个地址是单个密钥（eoa）")
        else:
            res["matches_address"] = res["derived_address"] == a[2].lower()
            res["digest"] = nodes[0]["digest"]
            data["decoded"] = res
            print(json.dumps(res, ensure_ascii=False, indent=1))
            if not res["matches_address"]:
                print("警告：由公钥推回的地址和目标地址不一致，不要采用，交人处理")
        ref = save(d, name or "msig-" + a[2][:10], Q_LASTTX, v, data)
    elif cmd == "usertx":
        pkg = (opt("--pkg") or "").lower()
        if at is None or not pkg:
            raise SystemExit("usertx 要写 --at <检查点> 和 --pkg <包ID>")
        v = {"o": a[2], "c": at + 1}
        data = gql(Q_USERTX, v)
        hit = None
        for n in reversed(data["transactions"]["nodes"]):
            calls = [c["function"] for c in n["kind"].get("commands", {}).get("nodes", []) if c.get("function")]
            if any(f["module"]["package"]["address"] == pkg for f in calls):
                hit = n
                break
        if not hit:
            raise SystemExit("最近 25 笔交易里没有直接调用这个包的：换一个常用对象再试；仍找不到时 P1 填 unconfirmed 并登记缺口")
        ref = save(d, name or "usertx-" + a[2][:10], Q_USERTX, v, {"transactions": {"nodes": [hit]}})
        print("交易 %s（检查点 %s）调用了：" % (hit["digest"], hit["effects"]["checkpoint"]["sequenceNumber"]))
        for c in hit["kind"]["commands"]["nodes"]:
            if c.get("function") and c["function"]["module"]["package"]["address"] == pkg:
                print("  %s::%s" % (c["function"]["module"]["name"], c["function"]["name"]))
        print("交易证据：tx:sui:mainnet:" + hit["digest"])
    elif cmd == "clmm-due":
        if at is None:
            raise SystemExit("clmm-due 要写 --at <检查点>")
        base = name or "clmm-due-" + a[2][:10]
        pdata = gql(Q_OBJECT, {"a": a[2], "c": at})
        pref = save(d, base + "-pool", Q_OBJECT, {"a": a[2], "c": at}, pdata)
        pool = pdata["object"]["asMoveObject"]["contents"]["json"]
        tnodes, tref = read_table(d, pool["tick_manager"]["ticks"]["id"], at, base + "-ticks")
        res = clmm_due(pool, tnodes)
        cmdline = "cmd:python3 工作流/scripts/sui_read.py <目录> clmm-due %s --at %d --name %s" % (a[2], at, base)
        out = {"command": cmdline, "inputs": {"pool": pref, "ticks": tref}, "result": res,
               "formula": "onchain/dex-onchain-security-rating-standard.md DX-F1.1"}
        raw = os.path.join(d, "证据", "raw")
        with open(os.path.join(raw, base + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        ref = "file:证据/raw/%s.json" % base
        print(json.dumps(res, ensure_ascii=False, indent=1))
        if not res["rebuild_ok"]:
            print("警告：%s。不要采用这组结果，读数记 unreadable 并登记缺口" % res["problem"])
        else:
            print("O3 里 due_a、due_b 两条读数：method 写 derived，method_detail 写上面的命令，evidence 写下面的引用")
    elif cmd == "bytecode-compare":
        pkg, ver = opt("--package"), opt("--version")
        if not pkg or not ver:
            raise SystemExit("bytecode-compare 要写 --package <包ID> 和 --version <版本>")
        ref = bytecode_compare(d, a[2], pkg.lower(), int(ver), at, name or "bytecode-" + pkg[:10] + "-v" + ver)
    else:
        raise SystemExit(__doc__)
    print("证据引用：" + ref)


if __name__ == "__main__":
    main()
