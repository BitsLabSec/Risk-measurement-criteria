"""Layer 0 合规与运营安全鉴证采集器：解析公开安全页／Trust Center 的 SOC 2 各变体、SOC 1、SOC 3 与 ISO 27001。"""
from __future__ import annotations

import html as html_lib
import re
from typing import Any

from .common import http_get_text, utc_now, utc_today

SOC2_PLUS_TYPE2_RE = re.compile(r"soc\s*2\s*\+\s*.*?\btype\s*(?:ii|2)\b", re.I)
SOC2_PLUS_TYPE1_RE = re.compile(r"soc\s*2\s*\+\s*.*?\btype\s*(?:i|1)\b", re.I)
SOC2_TYPE2_RE = re.compile(r"\bsoc\s*2\b[^.\n]{0,40}\btype\s*(?:ii|2)\b", re.I)
SOC2_TYPE1_RE = re.compile(r"\bsoc\s*2\b[^.\n]{0,40}\btype\s*(?:i|1)\b", re.I)
SOC2_GENERIC_RE = re.compile(r"\bsoc\s*2\b", re.I)
SOC3_RE = re.compile(r"\bsoc\s*3\b", re.I)
SOC1_TYPE2_RE = re.compile(r"\bsoc\s*1\b[^.\n]{0,40}\btype\s*(?:ii|2)\b", re.I)
SOC1_TYPE1_RE = re.compile(r"\bsoc\s*1\b[^.\n]{0,40}\btype\s*(?:i|1)\b", re.I)
ISO27001_RE = re.compile(r"\biso(?:/iec)?\s*27001(?::\d{4})?\b", re.I)

TSC_PATTERNS = [
    ("security", re.compile(r"\bsecurity\b", re.I)),
    ("availability", re.compile(r"\bavailability\b", re.I)),
    ("processing_integrity", re.compile(r"\bprocessing\s+integrity\b", re.I)),
    ("confidentiality", re.compile(r"\bconfidentiality\b", re.I)),
    ("privacy", re.compile(r"\bprivacy\b", re.I)),
]


def _extract_trust_criteria(snippet: str) -> list[str]:
    found = [name for name, pat in TSC_PATTERNS if pat.search(snippet)]
    if not found:
        # SOC 2 共同准则（CC）必含 Security
        found = ["security"]
    return found


def _allowed_mapping(standard: str, criteria: list[str]) -> tuple[list[str], list[str]]:
    if standard in ("soc1_type1", "soc1_type2"):
        return [], []
    services: list[str] = []
    if "security" in criteria:
        services.extend(["auth", "privileged"])
    if "availability" in criteria:
        services.append("resilience")
    if "processing_integrity" in criteria:
        services.append("business")
    assets = ["ops", "backend"] if services else []
    return assets, services


def parse_attestation_text(
    text: str,
    *,
    source_url: str,
    entity_scope: str = "未公开",
    verified_date: str | None = None,
) -> list[dict[str, Any]]:
    """从纯文本或去标签后的网页文本中提取结构化合规鉴证变体与 Trust Services Criteria。"""
    vdate = verified_date or utc_today()
    cleaned = " ".join(text.split())
    candidates: list[tuple[str, re.Match[str]]] = []

    matchers = [
        ("soc2_plus_type2", SOC2_PLUS_TYPE2_RE),
        ("soc2_plus_type1", SOC2_PLUS_TYPE1_RE),
        ("soc2_type2", SOC2_TYPE2_RE),
        ("soc2_type1", SOC2_TYPE1_RE),
        ("soc3", SOC3_RE),
        ("soc1_type2", SOC1_TYPE2_RE),
        ("soc1_type1", SOC1_TYPE1_RE),
        ("iso27001", ISO27001_RE),
    ]
    seen_standards: set[str] = set()
    for std, pat in matchers:
        m = pat.search(cleaned)
        if m and std not in seen_standards:
            seen_standards.add(std)
            candidates.append((std, m))

    # 若提到 SOC 2 但未写 Type I / II（常见于简化 Trust 页面），保守按 soc2_type1 记（封顶 partial）
    if not any(s.startswith("soc2") for s in seen_standards):
        m = SOC2_GENERIC_RE.search(cleaned)
        if m:
            candidates.append(("soc2_type1", m))

    results: list[dict[str, Any]] = []
    for idx, (std, m) in enumerate(candidates, start=1):
        snippet = cleaned[max(0, m.start() - 160):min(len(cleaned), m.end() + 260)]
        criteria = _extract_trust_criteria(snippet)
        assets, services = _allowed_mapping(std, criteria)
        vlevel = "public_disclosure_only"
        if re.search(r"bridge\s+letter|attestation\s+letter\s+reviewed|letter\s+verified", snippet, re.I):
            vlevel = "bridge_or_letter_verified"
        if re.search(r"full\s+soc\s*2\s+report\s+reviewed|reviewed\s+full\s+report", snippet, re.I):
            vlevel = "full_report_reviewed"

        opinion = "unknown"
        if re.search(r"\bunqualified\b", snippet, re.I):
            opinion = "unqualified"
        elif re.search(r"\bqualified\b", snippet, re.I):
            opinion = "qualified"
        elif re.search(r"\badverse\b", snippet, re.I):
            opinion = "adverse"
        elif re.search(r"\bdisclaimer\b", snippet, re.I):
            opinion = "disclaimer"

        results.append(
            {
                "id": f"AT{idx:02d}",
                "standard": std,
                "trust_criteria": criteria,
                "issuer": "Independent CPA Firm" if std.startswith("soc") else "Accredited ISO Certification Body",
                "entity_scope": entity_scope,
                "system_scope": snippet[:220],
                "period_start": "未公开",
                "period_end": "未公开",
                "active": True,
                "opinion": opinion,
                "verification_level": vlevel,
                "covered_asset_ids": assets,
                "covered_services": services,
                "verified_date": vdate,
                "url": source_url,
                "evidence": [source_url],
            }
        )
    return results


def parse_attestation_html(
    html: str,
    *,
    source_url: str,
    entity_scope: str = "未公开",
    verified_date: str | None = None,
) -> list[dict[str, Any]]:
    stripped = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", str(html or ""))
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    text = html_lib.unescape(stripped)
    return parse_attestation_text(
        text,
        source_url=source_url,
        entity_scope=entity_scope,
        verified_date=verified_date,
    )


def collect_attestations(
    page_urls: list[str] | None = None,
    *,
    entity_scope: str = "未公开",
    verified_date: str | None = None,
) -> dict[str, Any]:
    attestations: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for url in page_urls or []:
        try:
            _, body = http_get_text(url)
            parsed = parse_attestation_html(
                body,
                source_url=url,
                entity_scope=entity_scope,
                verified_date=verified_date,
            )
            attestations.extend(parsed)
        except Exception as exc:  # noqa: BLE001
            errors.append({"url": url, "error": str(exc)})
    for idx, att in enumerate(attestations, start=1):
        att["id"] = f"AT{idx:02d}"
    return {
        "schema": "bitsscore.collector.attestations.v1",
        "collected_at": utc_now(),
        "attestations": attestations,
        "errors": errors,
    }
