# -*- coding: utf-8 -*-
"""交付文件的 glossary：前端展示的固定条目的中英文名称和一句话说明。

来源只有两处，不重复：
- 中文名称和中文说明能在标准表格里找到的，从表格读（检查项、C1–D2、OR、H1–H3、A1–B3、八类资产、情报小项）；
- 英文、以及标准里没有现成说明的中文说明，写在 工作流/术语表.json。
export 用到的每个条目都必须有英文名称；说明要么中英都有，要么都没有。缺了直接报错。
"""
import json
import os
import re

import onchain

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
TERMS_PATH = os.path.join(HERE, "..", "术语表.json")
ONCHAIN_STD = "onchain/链上安全评估标准.md"
CODE_STD = "code-security/code-security-rating-standard.md"
BIZ_STD = "业务攻防/web3-business-security-rating-standard.md"
INTEL_STD = "盘外情报/offchain-intelligence-rating-standard.md"

_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def plain(text):
    """去掉 Markdown 链接、加粗和行内代码标记，只留文字。"""
    text = _LINK.sub(r"\1", text)
    return text.replace("**", "").replace("`", "").strip()


def _rows(rel, pattern):
    """读标准里的表格行：pattern 匹配第一列，返回 {第一列: [其余各列]}。"""
    out = {}
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("|"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            key = cols[0].strip("`")
            if re.fullmatch(pattern, key):
                out.setdefault(key, cols[1:])
    return out


def _standard_text():
    """从标准表格读出中文名称、中文说明和来源。"""
    zh = {}
    for stem in sorted(set(onchain.SPECIALTY_FILE.values())):
        rel = "onchain/%s-onchain-security-rating-standard.md" % stem
        for cid, cols in _rows(rel, r"[A-Z]{1,2}-[CFD]\d\.\d+[a-z]?").items():
            zh.setdefault("onchain.check." + cid, {"label": plain(cols[1]), "group": cols[0], "source": rel})
    for cid, cols in _rows(ONCHAIN_STD, r"OR-\d").items():
        zh["onchain.check." + cid] = {"label": plain(cols[0]), "group": "D1", "source": ONCHAIN_STD + "#53-通用预言机检查or"}
    for gid, cols in _rows(ONCHAIN_STD, r"[CFD]\d").items():
        zh["onchain.group." + gid] = {"label": plain(cols[0]), "desc": plain(cols[1])}
    for hid, cols in _rows(ONCHAIN_STD, r"H[1-3]").items():
        zh["onchain.consequence." + hid] = {"label": "%s · %s" % (hid, plain(cols[0])), "desc": "例如：" + plain(cols[1])}
    for aid, cols in _rows(CODE_STD, r"[AB]\d").items():
        zh["code.adjust." + aid] = {"label": plain(cols[1])}
    for aid, cols in _rows(BIZ_STD, r"[a-z]+").items():
        if len(cols) >= 3 and re.fullmatch(r"\d", cols[2]):
            zh["business.asset." + aid] = {"label": plain(cols[0]), "desc": plain(cols[1])}
    for iid, cols in _rows(INTEL_STD, r"(I[1-3]|S[1-5]|M[1-3]|G1|A[12]|SC[1-3])").items():
        zh["intel.item." + iid] = {"label": plain(cols[0]), "desc": "符合：" + plain(cols[1])}
    return zh


class Glossary:
    def __init__(self):
        with open(TERMS_PATH, encoding="utf-8") as f:
            self.terms = json.load(f)["terms"]
        self.std = _standard_text()
        self.used = {}

    def use(self, key, zh_label=None):
        """登记一个用到的条目，返回 key；zh_label 是节点上的中文名称（标准表格里没有时用它）。"""
        if key not in self.used:
            self.used[key] = zh_label
        return key

    def build(self):
        out, missing = {}, []
        for key in sorted(self.used):
            src, std = self.terms.get(key, {}), self.std.get(key, {})
            zh_label = std.get("label") or self.used[key]
            en_label = src.get("en")
            if not en_label or not zh_label:
                missing.append(key)
                continue
            zh_desc, en_desc = std.get("desc") or src.get("zh_desc"), src.get("en_desc")
            group = std.get("group")
            if key.startswith("onchain.check.") and group:
                g, gs = self.std.get("onchain.group." + group, {}), self.terms.get("onchain.group." + group, {})
                zh_desc = "%s %s：%s" % (group, g.get("label", ""), g.get("desc", ""))
                en_desc = "%s %s: %s" % (group, gs.get("en", ""), gs.get("en_desc", ""))
            if bool(zh_desc) != bool(en_desc):
                missing.append(key + "（说明只有一种语言）")
                continue
            out[key] = {"label": {"zh": zh_label, "en": en_label},
                        "description": {"zh": zh_desc, "en": en_desc} if zh_desc else None,
                        "source": std.get("source") or src.get("source")}
        if missing:
            raise ValueError("术语表.json 缺少英文：%s" % "、".join(missing))
        return out
