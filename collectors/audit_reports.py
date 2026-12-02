"""审计报告发现与元数据解析器（支持 GitHub `audits/` 目录、DefiLlama `audit_links`、本地/远程 PDF 文本扫描）。"""
from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path
from typing import Any
import urllib.parse

from .common import http_get_json, http_get_text, utc_now

KNOWN_FIRMS = [
    ("Trail of Bits", ("trail of bits", "trailofbits", "tob")),
    ("OtterSec", ("ottersec", "otter")),
    ("MoveBit", ("movebit",)),
    ("Zellic", ("zellic",)),
    ("OpenZeppelin", ("openzeppelin",)),
    ("Certora", ("certora",)),
    ("Code4rena", ("code4rena", "c4")),
    ("Sherlock", ("sherlock",)),
    ("MixBytes", ("mixbytes",)),
    ("Sigma Prime", ("sigma prime", "sigp")),
    ("ChainSecurity", ("chainsecurity",)),
    ("PeckShield", ("peckshield",)),
    ("ABDK", ("abdk",)),
    ("Cantina", ("cantina", "spearbit")),
    ("Spearbit", ("spearbit",)),
    ("CertiK", ("certik",)),
    ("Salus Security", ("salus",)),
    ("Veridise", ("veridise",)),
    ("Asymptotic", ("asymptotic",)),
    ("Pashov", ("pashov",)),
    ("Enigma Dark", ("enigma",)),
    ("Savant Chat", ("savant",)),
    ("SlowMist", ("slowmist",)),
    ("Halborn", ("halborn",)),
]

DATE_ISO_RE = re.compile(r"(?<![0-9])(20\d{2})[-_/](0[1-9]|1[0-2])(?:[-_/](0[1-9]|[12]\d|3[01]))?(?![0-9])")
MONTH_YEAR_RE = re.compile(
    r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(20\d{2})\b",
    re.I,
)
MONTH_NUM = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}
COMMIT_SHA_RE = re.compile(r"\b[0-9a-f]{40}\b")


def detect_firm(text: str) -> str:
    """按常见安全审计机构名称表识别出具方，未匹配返回 未知。"""
    low = str(text or "").lower()
    for canonical, aliases in KNOWN_FIRMS:
        if any(re.search(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])", low) for a in aliases):
            return canonical
    return "未知"


def detect_date(text: str) -> str | None:
    """从文件名或正文提取 ISO YYYY-MM-DD（仅到年月时补 -01）。"""
    s = str(text or "")
    m = DATE_ISO_RE.search(s)
    if m:
        day = m.group(3) or "01"
        return f"{m.group(1)}-{m.group(2)}-{day}"
    m2 = MONTH_YEAR_RE.search(s)
    if m2:
        mm = MONTH_NUM[m2.group(1)[:3].lower()]
        return f"{m2.group(2)}-{mm}-01"
    return None


def extract_pdf_text(source: bytes | str | Path, *, max_pages: int = 12) -> str:
    """跨平台提取 PDF 前几页文本；优先 pypdf，缺库时退化为 ASCII/UTF-8 可读字符串提取。"""
    raw_bytes = Path(source).read_bytes() if isinstance(source, (str, Path)) else source
    for mod_name in ("pypdf", "PyPDF2"):
        try:
            mod = __import__(mod_name)
            reader = mod.PdfReader(io.BytesIO(raw_bytes))
            parts = []
            for page in reader.pages[:max_pages]:
                parts.append(page.extract_text() or "")
            joined = "\n".join(parts).strip()
            if joined:
                return joined
        except Exception:  # noqa: BLE001
            continue
    # 回退：从无压缩文本流中提取连续可读 ASCII 段落（包含 commit hash 与日期）
    ascii_runs = re.findall(rb"[\x20-\x7e]{6,}", raw_bytes[:2_000_000])
    return "\n".join(r.decode("ascii", errors="ignore") for r in ascii_runs)


def parse_audit_entry(name: str, url: str, text_snippet: str = "") -> dict[str, Any]:
    """将单条报告名称/链接/正文摘要解析为结构化审计报告元数据。"""
    combined = f"{name}\n{url}\n{text_snippet[:4000]}"
    low = combined.lower()
    firm = detect_firm(combined)
    date = detect_date(combined)
    commits = list(dict.fromkeys(COMMIT_SHA_RE.findall(combined)))

    is_web_audit = bool(
        re.search(r"\b(web|frontend|pentest|penetration\s+test|aave\s+accounts|browser|extension|api\s+security)\b", low)
    ) and not re.search(r"\b(smart\s+contract|solidity|move\s+module|clmm|dlmm)\b", low)
    is_fv = bool(re.search(r"\b(formal\s+verification|prover|certora|lean\s*4|fv)\b", low))
    is_inc = bool(re.search(r"\b(incremental|migration|diff|v\d+\.\d+|upgrade|patch)\b", low))

    if is_web_audit:
        rtype = "external_web_audit"
        domain = "web_app"
    elif is_fv:
        rtype = "formal_verification"
        domain = "smart_contract"
    elif is_inc:
        rtype = "incremental_audit"
        domain = "smart_contract"
    else:
        rtype = "audit"
        domain = "smart_contract"

    return {
        "title": name.strip() or url,
        "firm": firm,
        "date": date,
        "type": rtype,
        "target_domain": domain,
        "url": url,
        "commit_candidates": commits,
        "scope_hint": name.strip(),
    }


def _github_headers() -> dict[str, str]:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    return {"Authorization": f"Bearer {tok}"} if tok else {}


def parse_github_tree_html(html_text: str, owner: str, repo: str, branch: str = "main") -> list[dict[str, Any]]:
    """从 GitHub 网页目录 HTML 解析 `/blob/<branch>/...(.pdf|.md|.txt)` 审计报告条目。"""
    pat = re.compile(
        rf'href="(/[^/"]+/[^/"]+/blob/[^/"]+/([^"?#]+\.(?:pdf|md|txt)))"',
        re.I,
    )
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rel_href, filename in pat.findall(html_text or ""):
        if not rel_href.lower().startswith(f"/{owner.lower()}/{repo.lower()}/"):
            continue
        url = "https://github.com" + rel_href
        if url in seen:
            continue
        seen.add(url)
        name = urllib.parse.unquote(filename.split("/")[-1])
        out.append(parse_audit_entry(name, url))
    return out


def scan_github_audits(repo_url: str, *, branch: str = "main", timeout: int = 12) -> list[dict[str, Any]]:
    """列出 GitHub 仓库根目录及常见审计目录中的报告（优先 API，限流时自动退回网页 tree 解析）。"""
    parsed = urllib.parse.urlparse(repo_url.rstrip("/"))
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        return []
    owner, repo = parts[0], parts[1].removesuffix(".git")
    found: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    gh_hdrs = _github_headers()

    for subdir in ("", "audits", "Audit", "docs/audits", "security/audits"):
        api_path = f"/{subdir}" if subdir else ""
        api = f"https://api.github.com/repos/{owner}/{repo}/contents{api_path}?ref={branch}"
        api_ok = False
        try:
            items = http_get_json(api, timeout=timeout, retries=0, headers=gh_hdrs)
            if isinstance(items, list):
                api_ok = True
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    html_url = item.get("html_url") or item.get("download_url")
                    name = item.get("name", "")
                    if not html_url or html_url in seen_urls:
                        continue
                    if item.get("type") == "file" and name.lower().endswith((".pdf", ".md", ".txt")):
                        seen_urls.add(html_url)
                        found.append(parse_audit_entry(name, html_url))
        except Exception:  # noqa: BLE001
            api_ok = False

        if not api_ok:
            web_url = (
                f"https://github.com/{owner}/{repo}"
                if not subdir
                else f"https://github.com/{owner}/{repo}/tree/{branch}/{subdir}"
            )
            try:
                _, body = http_get_text(web_url, timeout=timeout, retries=0)
                for entry in parse_github_tree_html(body, owner, repo, branch):
                    if entry["url"] not in seen_urls:
                        seen_urls.add(entry["url"])
                        found.append(entry)
            except Exception:  # noqa: BLE001
                continue
    return found


def scan_audit_page_links(page_url: str, *, timeout: int = 15) -> list[dict[str, Any]]:
    """从官方安全页/文档页提取包含 audit / security / pdf 的外链。"""
    try:
        final_url, body = http_get_text(page_url, timeout=timeout, retries=1)
    except Exception:  # noqa: BLE001
        return []
    links = re.findall(r'href=["\']([^"\']+)["\']', body, flags=re.I)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for href in links:
        abs_url = urllib.parse.urljoin(final_url, href)
        low = abs_url.lower()
        if not low.startswith(("http://", "https://")) or abs_url in seen:
            continue
        if low.endswith(".pdf") or any(k in low for k in ("audit", "trailofbits", "code4rena", "sherlock", "zellic", "certora", "ottersec", "movebit")):
            seen.add(abs_url)
            name = urllib.parse.unquote(abs_url.rstrip("/").split("/")[-1]) or abs_url
            out.append(parse_audit_entry(name, abs_url))
    return out


def collect_audit_reports(
    *,
    repos: list[str] | None = None,
    page_urls: list[str] | None = None,
    extra_urls: list[str] | None = None,
) -> dict[str, Any]:
    """汇总多个来源的公开审计报告与元信息。"""
    reports: list[dict[str, Any]] = []
    seen: set[str] = set()
    for repo in repos or []:
        for entry in scan_github_audits(repo):
            if entry["url"] not in seen:
                seen.add(entry["url"])
                reports.append(entry)
    for page in page_urls or []:
        for entry in scan_audit_page_links(page):
            if entry["url"] not in seen:
                seen.add(entry["url"])
                reports.append(entry)
    for u in extra_urls or []:
        if u not in seen:
            seen.add(u)
            name = urllib.parse.unquote(u.rstrip("/").split("/")[-1]) or u
            reports.append(parse_audit_entry(name, u))
    return {
        "collected_at": utc_now(),
        "reports": reports,
    }
