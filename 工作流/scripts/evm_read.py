#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EVM 链上读取工具（基于标准 JSON-RPC 的 eth_call，按区块号读历史状态）。

每次读取都把请求和完整响应存到 <评估目录>/证据/raw/<名字>.json，
并打印可以直接填进 evidence 的引用：file:证据/raw/<名字>.json

用法（<目录> 是评估目录，--block 是快照区块号，--rpc 是该链的 RPC 地址）：
  python3 evm_read.py <目录> clmm-due <池地址> --lens <TickLens地址> --block <区块号> --rpc <RPC> [--name 名字]
      DX-F1.1 用（Uniswap V3 及同布局的 CLMM）：读池子当前价格、当前 tick、记录的流动性和协议费，
      用 Uniswap 官方 TickLens 合约的 getPopulatedTicksInWord 按位图字读出全部已初始化 tick，
      按专项公式重建全部头寸的本金应得。TickLens 地址取项目官方前端或部署清单里登记的那个。

只读一张 tick 表（位图从最小 tick 到最大 tick 逐字读一遍），不逐个读头寸。
"""
import json
import os
import subprocess
import sys

Q96 = 1 << 96
MIN_TICK, MAX_TICK = -887272, 887272

SEL = {
    "slot0": "0x3850c7bd",
    "liquidity": "0x1a686502",
    "tickSpacing": "0xd0c93a7c",
    "token0": "0x0dfe1681",
    "token1": "0xd21220a7",
    "protocolFees": "0x1ad8b03b",
    "balanceOf": "0x70a08231",
    "getPopulatedTicksInWord": "0x351fb478",
}


def rpc(url, method, params):
    # 用系统 curl 发请求：系统自带 Python 的 TLS 版本旧，部分 RPC 握手失败
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    r = subprocess.run(["curl", "-sS", "--max-time", "60", "-H", "Content-Type: application/json",
                        "--data-binary", "@-", url], input=body, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("RPC 请求失败：%s" % r.stderr.strip())
    out = json.loads(r.stdout)
    if "error" in out:
        raise SystemExit("RPC 出错：%s" % out["error"])
    return out["result"]


def word_hex(v, bits=256):
    return "%064x" % (v % (1 << bits))


def signed(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def words(hexdata):
    h = hexdata[2:]
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


class Reader:
    def __init__(self, url, block):
        self.url, self.block, self.calls = url, block, []

    def call(self, to, data, label):
        res = rpc(self.url, "eth_call", [{"to": to, "data": data}, hex(self.block)])
        self.calls.append({"label": label, "to": to, "data": data, "result": res})
        return res


def get_sqrt_ratio_at_tick(tick):
    """逐行移植 Uniswap v3-core contracts/libraries/TickMath.sol 的 getSqrtRatioAtTick。"""
    abs_tick = -tick if tick < 0 else tick
    if abs_tick > MAX_TICK:
        raise ValueError("tick 超出范围")
    ratio = 0xfffcb933bd6fad37aa2d162d1a594001 if abs_tick & 0x1 else 0x100000000000000000000000000000000
    for bit, m in ((0x2, 0xfff97272373d413259a46990580e213a), (0x4, 0xfff2e50f5f656932ef12357cf3c7fdcc),
                   (0x8, 0xffe5caca7e10e4e61c3624eaa0941cd0), (0x10, 0xffcb9843d60f6159c9db58835c926644),
                   (0x20, 0xff973b41fa98c081472e6896dfb254c0), (0x40, 0xff2ea16466c96a3843ec78b326b52861),
                   (0x80, 0xfe5dee046a99a2a811c461f1969c3053), (0x100, 0xfcbe86c7900a88aedcffc83b479aa3a4),
                   (0x200, 0xf987a7253ac413176f2b074cf7815e54), (0x400, 0xf3392b0822b70005940c7a398e4b70f3),
                   (0x800, 0xe7159475a2c29b7443b29c7fa6e889d9), (0x1000, 0xd097f3bdfd2022b8845ad8f792aa5825),
                   (0x2000, 0xa9f746462d870fdf8a65dc1f90e061e5), (0x4000, 0x70d869a156d2a1b890bb3df62baf32f7),
                   (0x8000, 0x31be135f97d08fd981231505542fcfa6), (0x10000, 0x9aa508b5b7a84e1c677de54f3e99bc9),
                   (0x20000, 0x5d6af8dedb81196699c329225ee604), (0x40000, 0x2216e584f5fa1ea926041bedfe98),
                   (0x80000, 0x48a170391f7dc42444e8fa2)):
        if abs_tick & bit:
            ratio = (ratio * m) >> 128
    if tick > 0:
        ratio = ((1 << 256) - 1) // ratio
    return (ratio >> 32) + (0 if ratio % (1 << 32) == 0 else 1)


def read_pool(rd, pool):
    s0 = words(rd.call(pool, SEL["slot0"], "slot0"))
    pf = words(rd.call(pool, SEL["protocolFees"], "protocolFees"))
    t0 = "0x" + word_hex(words(rd.call(pool, SEL["token0"], "token0"))[0])[-40:]
    t1 = "0x" + word_hex(words(rd.call(pool, SEL["token1"], "token1"))[0])[-40:]
    bal = lambda t, k: words(rd.call(t, SEL["balanceOf"] + word_hex(int(pool, 16)), k))[0]  # noqa: E731
    return {
        "sqrt_price_x96": s0[0], "tick": signed(s0[1], 24),
        "liquidity": words(rd.call(pool, SEL["liquidity"], "liquidity"))[0],
        "tick_spacing": signed(words(rd.call(pool, SEL["tickSpacing"], "tickSpacing"))[0], 24),
        "token0": t0, "token1": t1,
        "protocol_fee0": pf[0], "protocol_fee1": pf[1],
        "balance0": bal(t0, "token0.balanceOf(pool)"), "balance1": bal(t1, "token1.balanceOf(pool)"),
    }


def read_ticks(rd, pool, lens, spacing):
    """TickLens.getPopulatedTicksInWord：逐个位图字读出已初始化的 tick（tick, liquidityNet, liquidityGross）。"""
    lo, hi = (MIN_TICK // spacing) >> 8, (MAX_TICK // spacing) >> 8
    ticks = []
    for w in range(lo, hi + 1):
        data = SEL["getPopulatedTicksInWord"] + word_hex(int(pool, 16)) + word_hex(w)
        ws = words(rd.call(lens, data, "getPopulatedTicksInWord(%d)" % w))
        n = ws[1]
        for i in range(n):
            t, net, gross = ws[2 + 3 * i: 5 + 3 * i]
            ticks.append((signed(t, 24), signed(net, 128), gross))
    return sorted(ticks)


def clmm_due(p, ticks):
    """按 DEX 专项 DX-F1.1：用 tick 表重建各相邻区间的流动性，逐区间算出本金应得后相加（Uniswap V3，Q64.96）。"""
    cur, cur_tick = p["sqrt_price_x96"], p["tick"]
    L, due0, due1, l_cur = 0, 0, 0, 0
    for (t0, net, _), (t1, _, _) in zip(ticks, ticks[1:]):
        L += net
        if L < 0:
            return {"rebuild_ok": False, "problem": "重建出负流动性，tick 表不完整"}
        if t0 <= cur_tick < t1:
            l_cur = L
        if L == 0:
            continue
        a, b = get_sqrt_ratio_at_tick(t0), get_sqrt_ratio_at_tick(t1)
        s = min(max(cur, a), b)
        due0 += L * Q96 * (b - s) // (s * b)
        due1 += L * (s - a) // Q96
    L += ticks[-1][1] if ticks else 0
    ok = l_cur == p["liquidity"] and L == 0
    return {"ticks": len(ticks), "due_token0": str(due0), "due_token1": str(due1),
            "balance_token0": str(p["balance0"]), "balance_token1": str(p["balance1"]),
            "reserved_token0": str(p["protocol_fee0"]), "reserved_token1": str(p["protocol_fee1"]),
            "liquidity_rebuilt": str(l_cur), "liquidity_recorded": str(p["liquidity"]), "rebuild_ok": ok,
            "problem": None if ok else "重建出的当前流动性和池子记录的不一致，或最后一个 tick 之后流动性不为 0：tick 表没读全"}


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        raise SystemExit(__doc__)
    d, cmd = a[0], a[1]
    opt = lambda k: a[a.index(k) + 1] if k in a else None  # noqa: E731
    if cmd != "clmm-due":
        raise SystemExit(__doc__)
    pool, lens, block, url = a[2].lower(), (opt("--lens") or "").lower(), opt("--block"), opt("--rpc")
    if not (lens and block and url):
        raise SystemExit("clmm-due 要写 --lens <TickLens地址> --block <区块号> --rpc <RPC>")
    block = int(block)
    base = opt("--name") or "clmm-due-" + pool[:10]
    rd = Reader(url, block)
    p = read_pool(rd, pool)
    ticks = read_ticks(rd, pool, lens, p["tick_spacing"])
    res = clmm_due(p, ticks)
    cmdline = "cmd:python3 工作流/scripts/evm_read.py <目录> clmm-due %s --lens %s --block %d --rpc %s --name %s" % (
        pool, lens, block, url, base)
    out = {"command": cmdline, "block": block, "rpc": url,
           "pool": {k: (str(v) if isinstance(v, int) else v) for k, v in p.items()},
           "ticks": [{"tick": t, "liquidityNet": str(n), "liquidityGross": str(g)} for t, n, g in ticks],
           "result": res, "formula": "onchain/dex-onchain-security-rating-standard.md DX-F1.1",
           "tick_math": "Uniswap v3-core contracts/libraries/TickMath.sol getSqrtRatioAtTick（逐行移植）",
           "calls": rd.calls}
    raw = os.path.join(d, "证据", "raw")
    os.makedirs(raw, exist_ok=True)
    with open(os.path.join(raw, base + ".json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if not res["rebuild_ok"]:
        print("警告：%s。不要采用这组结果，读数记 unreadable 并登记缺口" % res["problem"])
    else:
        print("O3 里 due_token0、due_token1 两条读数：method 写 derived，method_detail 写上面的命令，evidence 写下面的引用")
    print("证据引用：file:证据/raw/%s.json" % base)


if __name__ == "__main__":
    main()
