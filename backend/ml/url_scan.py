"""
URL scan helpers for PhishGuard.

This module extracts phishing features from a URL using both URL structure and
lightweight page inspection so the frontend can scan a pasted URL without
hardcoding any sample URLs.
"""

from __future__ import annotations

import ipaddress
import re
import ssl
import socket
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from backend.ml.predictor import FeatureInput


SHORTENERS = {
    "bit.ly",
    "t.co",
    "tinyurl.com",
    "goo.gl",
    "ow.ly",
    "bitly.com",
    "rebrand.ly",
    "is.gd",
    "cutt.ly",
}


@dataclass
class PageSignals:
    title: str = ""
    anchors: List[str] = field(default_factory=list)
    resources: List[str] = field(default_factory=list)
    forms: List[str] = field(default_factory=list)
    favicon: Optional[str] = None
    meta_refresh: bool = False


class _HTMLSignalParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.signals = PageSignals()
        self._in_title = False

    def handle_starttag(self, tag: str, attrs):
        attr_map = {name.lower(): value for name, value in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "a":
            href = attr_map.get("href")
            if href:
                self.signals.anchors.append(href)
        elif tag in {"img", "script", "link", "iframe"}:
            source = attr_map.get("src") or attr_map.get("href")
            if source:
                self.signals.resources.append(source)
            if tag == "link" and "icon" in (attr_map.get("rel") or "").lower():
                self.signals.favicon = attr_map.get("href")
        elif tag == "form":
            action = attr_map.get("action")
            if action is not None:
                self.signals.forms.append(action)
        elif tag == "meta":
            http_equiv = (attr_map.get("http-equiv") or "").lower()
            content = (attr_map.get("content") or "").lower()
            if http_equiv == "refresh" or "url=" in content:
                self.signals.meta_refresh = True

    def handle_endtag(self, tag: str):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str):
        if self._in_title:
            self.signals.title += data.strip() + " "


def _normalize_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        raise ValueError("URL is required")
    if "://" not in url:
        url = f"http://{url}"
    return url


def _safe_parse(url: str):
    parsed = urlparse(url)
    if not parsed.hostname:
        raise ValueError("Could not parse hostname from URL")
    return parsed


def _is_ip_host(hostname: str) -> bool:
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        return False


def _looks_random(hostname: str) -> bool:
    labels = [part for part in hostname.split(".") if part]
    if not labels:
        return False
    longest = max(labels, key=len)
    digit_ratio = sum(ch.isdigit() for ch in longest) / max(len(longest), 1)
    vowel_ratio = sum(ch in "aeiou" for ch in longest.lower()) / max(len(longest), 1)
    consonant_clusters = re.search(r"[bcdfghjklmnpqrstvwxyz]{5,}", longest.lower()) is not None
    if len(longest) >= 12:
        return digit_ratio > 0.35 or vowel_ratio < 0.2 or consonant_clusters
    if len(longest) >= 6:
        return vowel_ratio < 0.16 or digit_ratio > 0.45 or consonant_clusters
    return False


def _lexical_risk_score(hostname: str, path: str) -> int:
    score = 0
    labels = [part for part in hostname.split(".") if part]
    longest = max(labels, key=len) if labels else ""
    if longest:
        digit_ratio = sum(ch.isdigit() for ch in longest) / max(len(longest), 1)
        vowel_ratio = sum(ch in "aeiou" for ch in longest.lower()) / max(len(longest), 1)
        if len(longest) >= 6 and (vowel_ratio < 0.25 or digit_ratio > 0.2):
            score += 1
        if len(longest) >= 10 and vowel_ratio < 0.35:
            score += 1

    lower_path = path.lower()
    suspicious_tokens = (
        "login",
        "session",
        "signin",
        "sign",
        "verify",
        "confirm",
        "account",
        "accounts",
        "webmail",
        "admin",
        "user-info",
        "websc_signin",
        "office",
        "sharepoint",
        "cmd",
        "idmswebauth",
        "support",
    )
    if any(token in lower_path for token in suspicious_tokens):
        score += 1

    if len([segment for segment in path.split("/") if segment]) >= 3:
        score += 1

    return score


def _is_external(candidate: str, base_hostname: str, base_scheme: str, base_netloc: str) -> bool:
    if not candidate:
        return False
    lower = candidate.strip().lower()
    if lower.startswith(("javascript:", "mailto:", "#", "/", "./", "../")):
        return False
    parsed = urlparse(urljoin(f"{base_scheme}://{base_netloc}/", candidate))
    if not parsed.hostname:
        return False
    return parsed.hostname != base_hostname


def _count_external(items: List[str], base_hostname: str, base_scheme: str, base_netloc: str) -> Tuple[int, int]:
    total = len(items)
    external = sum(1 for item in items if _is_external(item, base_hostname, base_scheme, base_netloc))
    return external, total


def _ratio_score(external: int, total: int) -> int:
    if total == 0:
        return 0
    ratio = external / total
    if ratio >= 0.5:
        return -1
    if ratio >= 0.2:
        return 0
    return 1


def _apply_sparse_fallback(values: Dict[str, int]) -> None:
    """Keep URL-structure signals, but avoid forcing page-only fields to phishing.

    When a site blocks crawling, the scanner still has the URL itself. Treat the
    missing page as unknown instead of suspicious so legitimate sites are not
    over-penalized just because they returned 403, timed out, or failed TLS.
    """

    for field_name in ("Favicon", "Request_URL", "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email"):
        if values.get(field_name, 0) == -1:
            continue
        values[field_name] = 0

    if values.get("Abnormal_URL", 0) == 1:
        values["Abnormal_URL"] = 0
    if values.get("Redirect", 0) == 1:
        values["Redirect"] = 0


def _count_url_risk(values: Dict[str, int]) -> int:
    url_fields = (
        "having_IP_Address",
        "URL_Length",
        "Shortining_Service",
        "having_At_Symbol",
        "double_slash_redirecting",
        "Prefix_Suffix",
        "having_Sub_Domain",
        "SSLfinal_State",
        "Domain_registeration_length",
        "port",
        "HTTPS_token",
        "age_of_domain",
        "DNSRecord",
        "web_traffic",
        "Page_Rank",
        "Google_Index",
        "Links_pointing_to_page",
        "Statistical_report",
    )
    return sum(1 for field_name in url_fields if values.get(field_name, 0) == -1)


def _fetch_page(url: str) -> tuple[str, str, str, _HTMLSignalParser, bool, int]:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
            )
        },
    )
    context = ssl.create_default_context()
    with urlopen(request, timeout=8, context=context) as response:
        final_url = response.geturl()
        status = int(getattr(response, "status", 200) or 200)
        content_type = (response.headers.get("Content-Type") or "").lower()
        raw = response.read(500_000)
        text = raw.decode("utf-8", errors="ignore")
        parser = _HTMLSignalParser()
        if "html" in content_type or "xml" in content_type or text.lstrip().startswith("<"):
            try:
                parser.feed(text)
            except Exception:
                pass
        return final_url, content_type, text, parser, response.geturl() != url, status


def extract_url_features(raw_url: str) -> tuple[FeatureInput, Dict[str, str]]:
    url = _normalize_url(raw_url)
    parsed = _safe_parse(url)
    hostname = parsed.hostname or ""
    base_scheme = parsed.scheme or "http"
    base_netloc = parsed.netloc or hostname
    path = parsed.path or ""

    values: Dict[str, int] = {field: 0 for field in FeatureInput.model_fields}
    reasons: Dict[str, str] = {}

    values["having_IP_Address"] = -1 if _is_ip_host(hostname) else 1

    length = len(url)
    values["URL_Length"] = -1 if length > 90 else 0 if length > 55 else 1

    values["Shortining_Service"] = -1 if any(shortener in hostname for shortener in SHORTENERS) else 1
    values["having_At_Symbol"] = -1 if "@" in url else 1
    values["double_slash_redirecting"] = -1 if url[len(base_scheme) + 3 :].find("//") != -1 else 1
    values["Prefix_Suffix"] = -1 if "-" in hostname else 1

    subdomain_count = max(len([part for part in hostname.split(".") if part]), 0)
    values["having_Sub_Domain"] = -1 if subdomain_count >= 4 or (subdomain_count == 3 and len(hostname) > 24) else 1

    values["SSLfinal_State"] = 1 if parsed.scheme == "https" else -1
    values["Domain_registeration_length"] = -1 if len(hostname) > 18 or _looks_random(hostname) else 1
    values["port"] = -1 if parsed.port and parsed.port not in {80, 443} else 1
    values["HTTPS_token"] = -1 if "https" in hostname else 1

    values["age_of_domain"] = -1 if _looks_random(hostname) or len(path) > 35 else 0
    values["DNSRecord"] = 1
    values["web_traffic"] = -1 if _looks_random(hostname) else 0
    values["Page_Rank"] = 0
    values["Google_Index"] = 0
    values["Links_pointing_to_page"] = -1 if len(path.split("/")) >= 5 else 0
    values["Statistical_report"] = -1 if any(token in url.lower() for token in ("warning", "login", "verify", "confirm", "secure", "account")) else 0

    try:
        final_url, content_type, html, parser, redirected, status = _fetch_page(url)
        final_parsed = urlparse(final_url)
        final_hostname = final_parsed.hostname or hostname
        external_resources, total_resources = _count_external(parser.signals.resources, final_hostname, final_parsed.scheme or base_scheme, final_parsed.netloc or base_netloc)
        external_anchors, total_anchors = _count_external(parser.signals.anchors, final_hostname, final_parsed.scheme or base_scheme, final_parsed.netloc or base_netloc)
        external_forms, total_forms = _count_external(parser.signals.forms, final_hostname, final_parsed.scheme or base_scheme, final_parsed.netloc or base_netloc)

        if parser.signals.favicon:
            values["Favicon"] = -1 if _is_external(parser.signals.favicon, final_hostname, final_parsed.scheme or base_scheme, final_parsed.netloc or base_netloc) else 1
            reasons["Favicon"] = parser.signals.favicon
        else:
            values["Favicon"] = -1 if "html" in content_type else 0

        values["Request_URL"] = _ratio_score(external_resources, total_resources)
        values["URL_of_Anchor"] = _ratio_score(external_anchors, total_anchors)
        values["Links_in_tags"] = _ratio_score(external_resources, total_resources)
        values["SFH"] = -1 if total_forms and external_forms > 0 else (1 if total_forms else 0)
        values["Submitting_to_email"] = -1 if "mailto:" in html.lower() else 1
        values["Abnormal_URL"] = -1 if final_hostname != hostname or parser.signals.meta_refresh or _looks_random(final_hostname) else 1
        values["Redirect"] = -1 if redirected or parser.signals.meta_refresh else 1

        if parser.signals.title:
            title = parser.signals.title.strip().lower()
            if any(token in title for token in ("warning", "verify", "login", "confirm", "alert", "security")):
                values["Abnormal_URL"] = -1

        # If the page is extremely sparse or unreachable, treat that as suspicious instead of neutral.
        if status >= 400:
            values["Abnormal_URL"] = -1
            values["Redirect"] = -1
            values["SFH"] = -1

        reasons["fetched_url"] = final_url
        reasons["status"] = str(status)
    except Exception as exc:
        reasons["fetch_error"] = str(exc)
        url_risk = _count_url_risk(values) + _lexical_risk_score(hostname, path)
        if url_risk >= 2:
            for field_name in ("Favicon", "Request_URL", "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email", "Abnormal_URL", "Redirect"):
                if values.get(field_name, 0) == 0:
                    values[field_name] = -1
        else:
            _apply_sparse_fallback(values)

    return FeatureInput(**values), reasons
