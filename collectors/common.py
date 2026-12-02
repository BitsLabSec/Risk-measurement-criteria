"""代理感知 HTTP/JSON 工具、规范化 Slug、通用留痕与 URL 提取辅助模块。"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = "BitsScore-Collector/1.0 (+https://github.com/BitsLabSec/Risk-measurement-criteria)"
URL_RE = re.compile(r"https?://[^\s\"'<>()\[\]{}]+")


def utc_now() -> str:
    """返回标准 UTC ISO8601 时间戳（以 Z 结尾）。"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_today() -> str:
    """返回标准 UTC 日期（YYYY-MM-DD）。"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def slugify(text: str) -> str:
    """把项目名规整为小写连字符 slug。"""
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)


def slug_candidates(query: str, extra_hints: list[str] | None = None) -> list[str]:
    """生成各平台常用的项目 slug 候选列表并去重保序。"""
    base = slugify(query)
    stripped = slugify(re.sub(r"\b(protocol|network|finance|dao|labs|v\d+)\b", "", str(query), flags=re.I))
    raw = [
        base,
        stripped,
        f"{stripped}-protocol" if stripped else "",
        f"{stripped}protocol" if stripped else "",
        *(extra_hints or []),
    ]
    seen: set[str] = set()
    out: list[str] = []
    for item in raw:
        val = slugify(item)
        if val and val not in seen:
            seen.add(val)
            out.append(val)
    return out


def _build_opener() -> urllib.request.OpenerDirector:
    proxy = (
        os.environ.get("BITSSCORE_PROXY")
        or os.environ.get("HTTPS_PROXY")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("https_proxy")
        or os.environ.get("http_proxy")
    )
    if proxy:
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    return urllib.request.build_opener()


def http_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: int = 20,
    retries: int = 2,
) -> tuple[int, str, bytes]:
    """带重试和代理支持的 HTTP 请求，返回 (status_code, final_url, body_bytes)。"""
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/html;q=0.9, */*;q=0.8"}
    if headers:
        req_headers.update(headers)
    opener = _build_opener()
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
            with opener.open(req, timeout=timeout) as resp:
                return resp.status, resp.geturl(), resp.read()
        except urllib.error.HTTPError as err:
            # 4xx 页面不值得重试，直接抛出供调用方区分 404 与网络故障
            if 400 <= err.code < 500:
                raise
            last_err = err
        except Exception as err:  # noqa: BLE001
            last_err = err
        if attempt < retries:
            time.sleep(0.5 * (attempt + 1))
    assert last_err is not None
    raise last_err


def http_get_text(url: str, *, timeout: int = 20, retries: int = 2, headers: dict[str, str] | None = None) -> tuple[str, str]:
    """GET 文本/HTML 页面，返回 (final_url, decoded_text)。"""
    _, final_url, raw = http_request(url, timeout=timeout, retries=retries, headers=headers)
    return final_url, raw.decode("utf-8", errors="replace")


def http_get_json(url: str, *, timeout: int = 20, retries: int = 2, headers: dict[str, str] | None = None) -> Any:
    """GET JSON 接口并解析返回 Python 对象。"""
    _, text = http_get_text(url, timeout=timeout, retries=retries, headers=headers)
    return json.loads(text)


def http_post_json(
    url: str,
    payload: Any,
    *,
    timeout: int = 20,
    retries: int = 2,
    headers: dict[str, str] | None = None,
) -> Any:
    """POST JSON 并解析响应。"""
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    data = json.dumps(payload).encode("utf-8")
    _, _, raw = http_request(url, method="POST", headers=hdrs, body=data, timeout=timeout, retries=retries)
    return json.loads(raw.decode("utf-8", errors="replace"))


def save_json(path: str | Path, data: Any) -> Path:
    """规范写出 UTF-8 JSON（POSIX / 已由调用方保证）。"""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def save_raw_artifact(raw_dir: str | Path, name: str, payload: Any) -> str:
    """将原始响应落盘并返回相对于评估目录的 POSIX 证据路径（file:证据/raw/... 友好）。"""
    d = Path(raw_dir)
    d.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9._-]+", "-", name).strip("-") or hashlib.sha1(str(name).encode()).hexdigest()[:10]
    if not safe.endswith((".json", ".txt", ".html")):
        safe += ".json" if isinstance(payload, (dict, list)) else ".txt"
    p = d / safe
    if isinstance(payload, (dict, list)):
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        p.write_text(str(payload), encoding="utf-8")
    return p.as_posix()


def extract_urls(text: str) -> list[str]:
    """从文本中提取去重保序的 HTTP(S) URL 列表。"""
    seen: set[str] = set()
    out: list[str] = []
    for raw in URL_RE.findall(str(text or "")):
        cleaned = raw.rstrip(".,;:)'\"`]")
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out
