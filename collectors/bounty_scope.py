"""多平台 Bug Bounty 作用域采集与确定性解析器（Immunefi / HackenProof / Sherlock / Cantina / HackerOne / 官方页）。

关键安全边界：
- 对明确排除 websites/frontend/API/servers 或仅有合约资产的赏金，一律判定为 `smart_contract_only`，
  `covered_asset_ids` 与 `covered_services` 严禁包含前端/API/后端等非合约业务资产；
- 只有明确列出有效 URL/域名/Web/App 目标且未将其排除的活跃赏金，才映射出对应的业务攻防覆盖范围。
"""
from __future__ import annotations

import concurrent.futures
import html as html_lib
import json
import re
from typing import Any
import urllib.parse

from .common import http_get_text, slug_candidates, utc_now, utc_today

NEXT_DATA_RE = re.compile(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
MONEY_RE = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)\s*([kKmMbB])?")
URL_IN_TEXT_RE = re.compile(r"https?://[^\s\"'<>()\[\]{}]+")
WILDCARD_DOMAIN_RE = re.compile(r"(?:\*\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.IGNORECASE)
STATIC_ASSET_EXT_RE = re.compile(r"\.(?:js|mjs|css|png|jpg|jpeg|gif|svg|webp|woff2?|ttf|ico)(?:$|\?)", re.I)

CONTRACT_EXCLUSION_PATTERNS = (
    re.compile(r"websites?\s*(?:,|/|&|\band\b).*?(?:out of scope|excluded|not covered)", re.I),
    re.compile(r"(?:well as|and)\s+websites\s*\(e\.g\.", re.I),
    re.compile(r"frontend(?:\s+ui)?\s*(?:bugs?|issues?)?.*?(?:out of scope|excluded|not covered)", re.I),
    re.compile(r"(?:domains?|dns|servers? of websites).*?(?:out of scope|excluded)", re.I),
    re.compile(r"(?:smart[- ]contract(?:s)? only|bug bounty.*?(?:excludes?|does not cover).*?(?:web|frontend))", re.I),
    re.compile(r"(?:out of scope|excluded)[^.\n]{0,120}\b(?:websites?|frontend|web app(?:lication)?s?|servers?)\b", re.I),
)

IGNORED_TARGET_HOSTS = {
    "immunefi.com",
    "immunefi.foundation",
    "zendesk.com",
    "hackenproof.com",
    "sherlock.xyz",
    "audits.sherlock.xyz",
    "cantina.xyz",
    "hackerone.com",
    "github.com",
    "twitter.com",
    "x.com",
    "t.co",
    "discord.com",
    "discord.gg",
    "t.me",
    "facebook.com",
    "linkedin.com",
    "youtube.com",
    "youtu.be",
    "medium.com",
    "forbes.com",
    "reddit.com",
    "googletagmanager.com",
    "google-analytics.com",
    "fonts.googleapis.com",
    "gstatic.com",
    "google.com",
    "gitbook.com",
    "fontawesome.com",
    "cloudfront.net",
    "sentry.io",
    "cdn.jsdelivr.net",
    "unpkg.com",
    "cloudflare.com",
    "cookiebot.com",
    "intercom.io",
    "schema.org",
    "w3.org",
    "nextjs.org",
}


def strip_html(raw: str) -> str:
    """移除 HTML 标签与脚本，得到纯文本用于确定性模式匹配。"""
    no_script = SCRIPT_STYLE_RE.sub(" ", raw or "")
    text = TAG_RE.sub(" ", no_script)
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _parse_money_amounts(text: str) -> float:
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}
    best = 0.0
    for num_s, unit in MONEY_RE.findall(text or ""):
        try:
            val = float(num_s.replace(",", "")) * mult.get(unit.lower(), 1.0)
            if val <= 50_000_000:
                best = max(best, val)
        except ValueError:
            continue
    return best


def _extract_next_data(raw_html: str) -> dict[str, Any] | None:
    m = NEXT_DATA_RE.search(raw_html or "")
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def _collect_strings(obj: Any, out: list[str] | None = None) -> list[str]:
    if out is None:
        out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for item in obj:
            _collect_strings(item, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_strings(v, out)
    return out


def _scope_text_slice(platform: str, raw_or_plain: str, is_plain: bool = False) -> str:
    """尽量截取平台页面里的 In-Scope 区域，减少页眉页脚社媒外链干扰。"""
    txt = raw_or_plain if is_plain else strip_html(raw_or_plain)
    if platform.lower() == "hackenproof":
        m = re.search(r"Target\s+Type\s+Severity\s+(.*?)(?:Focus Area|OUT OF SCOPE VULNERABILITIES)", txt, re.I)
        if m:
            return m.group(1)
        m2 = re.search(r"In scope\s+(.*?)(?:Focus Area|OUT OF SCOPE VULNERABILITIES)", txt, re.I)
        if m2:
            return m2.group(1)
    return txt


def _extract_candidate_targets(
    raw: str,
    next_data: dict[str, Any] | None,
    page_url: str,
    *,
    platform: str = "",
) -> tuple[list[str], list[str], list[str]]:
    """从页面范围区或 __NEXT_DATA__ 中抽取 URL、域名通配符和代码仓库目标。"""
    plain = strip_html(raw)
    scoped_plain = _scope_text_slice(platform, plain, is_plain=True)
    blob = scoped_plain if platform.lower() == "hackenproof" else raw
    if next_data:
        blob += "\n" + "\n".join(_collect_strings(next_data))
    urls: list[str] = []
    repos: list[str] = []
    domains: list[str] = []
    seen_u: set[str] = set()
    seen_r: set[str] = set()
    seen_d: set[str] = set()

    page_host = (urllib.parse.urlparse(page_url).hostname or "").lower()
    for u in URL_IN_TEXT_RE.findall(blob):
        clean = u.rstrip(".,;:)'\"`]")
        if STATIC_ASSET_EXT_RE.search(clean):
            continue
        parsed = urllib.parse.urlparse(clean)
        host = (parsed.hostname or "").lower()
        if not host:
            continue
        if host == "github.com":
            if clean not in seen_r and len(parsed.path.strip("/").split("/")) >= 2:
                seen_r.add(clean)
                repos.append(clean)
            continue
        if any(host == ig or host.endswith("." + ig) for ig in IGNORED_TARGET_HOSTS):
            continue
        if clean not in seen_u:
            seen_u.add(clean)
            urls.append(clean)

    for d in WILDCARD_DOMAIN_RE.findall(scoped_plain):
        dl = d.lower()
        if not dl.startswith("*.") and not any(dl.endswith(tld) for tld in (".com", ".io", ".xyz", ".finance", ".zone", ".org", ".app", ".net")):
            continue
        bare = dl.lstrip("*.")
        if bare == page_host or any(bare == ig or bare.endswith("." + ig) for ig in IGNORED_TARGET_HOSTS):
            continue
        if dl not in seen_d:
            seen_d.add(dl)
            domains.append(dl)

    return urls, domains, repos


def parse_bounty_document(
    platform: str,
    url: str,
    raw_html: str,
    *,
    verified_date: str | None = None,
    evidence: list[str] | None = None,
) -> dict[str, Any]:
    """将单个 Bug Bounty 页面的 HTML/文本确定性解析为标准 Bounty 作用域记录。"""
    vdate = verified_date or utc_today()
    next_data = _extract_next_data(raw_html)
    plain = strip_html(raw_html)
    combined_text = plain
    if next_data:
        combined_text += " " + " ".join(_collect_strings(next_data))

    inactive_markers = (
        "program paused",
        "program ended",
        "bounty paused",
        "archived program",
        "this bounty is closed",
        "no longer accepting submissions",
    )
    active = not any(m in combined_text.lower() for m in inactive_markers)

    # 提取标题
    title = f"{platform} Bug Bounty"
    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html or "", re.I | re.S)
    if title_match:
        t_clean = strip_html(title_match.group(1)).split("|")[0].strip()
        if t_clean:
            title = t_clean

    max_reward = _parse_money_amounts(combined_text)
    in_urls, in_domains, in_repos = _extract_candidate_targets(raw_html, next_data, url, platform=platform)

    exclusions: list[str] = []
    web_excluded = False
    for pat in CONTRACT_EXCLUSION_PATTERNS:
        m = pat.search(combined_text)
        if m:
            exclusions.append(m.group(0).strip())
            web_excluded = True

    has_web_keywords = bool(
        re.search(
            r"\b(websites?\s*(?:and|&|/)\s*applications?|in\s+scope\s+vulnerabilities:\s*web|web\s+app(?:lication)?|dapp|frontend|xss|csrf|idor)\b",
            combined_text,
            re.I,
        )
    )
    has_api_keywords = bool(re.search(r"\b(api|graphql|rest\s+endpoints?|rpc\s+endpoints?)\b", combined_text, re.I))
    has_app_keywords = bool(re.search(r"\b(mobile\s+app|ios|android|apk|ipa)\b", combined_text, re.I))
    has_contract_keywords = bool(
        re.search(r"\b(smart\s+contracts?|move\s+modules?|solidity|assets\s+in\s+scope|out\s+of\s+scope\s+vulnerabilities:\s*smart\s+contracts)\b", combined_text, re.I)
    )

    # 仅在未被排除、且确实存在 Web/域名目标（或明确的 Web 赏金项目页）时才归类为非合约覆盖
    web_targets = [t for t in [*in_urls, *in_domains] if t]
    hp_contract_program = (
        platform.lower() == "hackenproof"
        and (
            "smart contracts" in title.lower()
            or "out of scope vulnerabilities: smart contracts" in combined_text.lower()
        )
        and not web_targets
    )
    if web_excluded or hp_contract_program or not web_targets:
        scope_kind = "smart_contract_only"
        covered_assets: list[str] = []
        covered_services: list[str] = []
    else:
        covered_assets = ["frontend"]
        covered_services = ["auth", "signing", "business", "resilience"]
        if has_api_keywords or any("api." in t.lower() for t in web_targets):
            covered_assets.append("api")
            covered_services.append("transaction")
        if has_app_keywords:
            covered_assets.append("app")
        if len(covered_assets) > 1 or (has_contract_keywords and web_targets):
            scope_kind = "full_stack" if has_contract_keywords else ("api" if covered_assets == ["api"] else "web_app")
        else:
            scope_kind = "web_app"

    # 保序去重 covered_assets & covered_services
    covered_assets = list(dict.fromkeys(covered_assets))
    covered_services = list(dict.fromkeys(covered_services))

    targets = list(dict.fromkeys([*in_urls, *in_domains, *in_repos])) or [url]
    return {
        "platform": platform,
        "title": title,
        "url": url,
        "active": active,
        "scope_kind": scope_kind,
        "max_reward_usd": max_reward,
        "in_scope_targets": targets,
        "in_scope_urls": in_urls,
        "in_scope_domains": in_domains,
        "in_scope_repos": in_repos,
        "out_of_scope": list(dict.fromkeys(exclusions)),
        "covered_asset_ids": covered_assets,
        "covered_services": covered_services,
        "verified_date": vdate,
        "evidence": list(dict.fromkeys(evidence or [url])),
    }


def _candidate_probe_urls(slugs: list[str], extra_urls: list[str] | None = None) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for slug in slugs:
        out.extend(
            [
                ("Immunefi", f"https://immunefi.com/bug-bounty/{slug}/"),
                ("HackenProof", f"https://hackenproof.com/programs/{slug}"),
                ("HackenProof", f"https://hackenproof.com/programs/{slug}-web"),
                ("HackenProof", f"https://hackenproof.com/programs/{slug}-smart-contracts"),
                ("Cantina", f"https://cantina.xyz/bounties/{slug}"),
                ("Sherlock", f"https://audits.sherlock.xyz/bug-bounties/{slug}"),
                ("HackerOne", f"https://hackerone.com/{slug}"),
            ]
        )
    for u in extra_urls or []:
        low = u.lower()
        if "immunefi.com" in low:
            plat = "Immunefi"
        elif "hackenproof.com" in low:
            plat = "HackenProof"
        elif "sherlock.xyz" in low:
            plat = "Sherlock"
        elif "cantina.xyz" in low:
            plat = "Cantina"
        elif "hackerone.com" in low:
            plat = "HackerOne"
        else:
            plat = "Official"
        out.append((plat, u))
    seen: set[str] = set()
    uniq: list[tuple[str, str]] = []
    for plat, u in out:
        if u not in seen:
            seen.add(u)
            uniq.append((plat, u))
    return uniq


def _is_valid_bounty_page(platform: str, raw_html: str, final_url: str) -> bool:
    low = raw_html[:5000].lower()
    if any(tok in low for tok in ("page not found", "404 not found", "doesn't exist", "bounty not found")):
        return False
    plain = strip_html(raw_html).lower()
    if platform == "Immunefi":
        return "immunefi.com/" in final_url and ("maximum bounty" in plain or "assets in scope" in plain)
    if platform == "HackenProof":
        return "hackenproof.com/programs/" in final_url and ("scope" in plain or "reward" in plain or "bounty" in plain)
    if platform == "Sherlock":
        return "sherlock" in final_url and ("bounty" in plain or "scope" in plain)
    if platform == "Cantina":
        return "cantina.xyz/" in final_url and ("bounty" in plain or "reward" in plain or "scope" in plain)
    if platform == "HackerOne":
        return "hackerone.com/" in final_url and ("scope" in plain or "bounty" in plain)
    return "bounty" in plain or "vulnerability" in plain or "rewards" in plain


def collect_bounties(
    query: str,
    *,
    slug_hints: list[str] | None = None,
    extra_urls: list[str] | None = None,
    timeout: int = 10,
) -> dict[str, Any]:
    """并发抓取项目跨平台的公开 Bug Bounty 页面并解析作用域。"""
    slugs = slug_candidates(query, slug_hints)
    probes = _candidate_probe_urls(slugs, extra_urls)
    found: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    def _run_probe(item: tuple[str, str]) -> tuple[str, str, dict[str, Any] | None, str | None]:
        platform, url = item
        try:
            final_url, raw_html = http_get_text(url, timeout=timeout, retries=0)
            if not _is_valid_bounty_page(platform, raw_html, final_url):
                return platform, url, None, None
            return platform, url, parse_bounty_document(platform, final_url, raw_html), None
        except Exception as err:  # noqa: BLE001
            return platform, url, None, str(err)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for platform, url, parsed, err in pool.map(_run_probe, probes):
            if err:
                errors.append({"platform": platform, "url": url, "error": err})
            elif parsed and not any(x["url"] == parsed["url"] for x in found):
                found.append(parsed)

    return {
        "query": query,
        "collected_at": utc_now(),
        "bounties": found,
        "probe_errors": errors,
    }
