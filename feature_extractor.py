"""Conservative URL/HTML feature extraction for the PhishGuard research prototype.

Only features that can be approximated from the submitted URL and fetched page are used.
External reputation, registration-age and popularity features are intentionally excluded.
"""
from __future__ import annotations
import ipaddress
import re
import socket
import ssl
from urllib.parse import urlparse, urljoin
from collections import Counter

import requests
from bs4 import BeautifulSoup

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "cutt.ly", "rb.gy", "shorturl.at", "rebrand.ly"
}
USER_AGENT = "PhishGuardAcademicResearch/1.0"
TIMEOUT = (4, 7)
MAX_BYTES = 1_500_000
MAX_REDIRECTS = 4

class ScanError(Exception):
    """Raised when a URL cannot be safely or reliably inspected."""

def _normalise_url(value: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ScanError("Enter a website URL.")
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value) and not re.match(r"^https?://", value, re.I):
        raise ScanError("Only HTTP and HTTPS website URLs are supported.")
    if not re.match(r"^https?://", value, re.I):
        value = "https://" + value
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ScanError("Only valid HTTP or HTTPS website URLs are supported.")
    if parsed.username or parsed.password:
        raise ScanError("URLs containing embedded usernames or passwords are not accepted.")
    try:
        _ = parsed.port  # Forces urllib to validate malformed/out-of-range ports.
    except ValueError:
        raise ScanError("The URL contains an invalid port number.")
    host = parsed.hostname.rstrip(".")
    if not host or any(ch.isspace() for ch in host):
        raise ScanError("The URL contains an invalid hostname.")
    return value

def _validate_public_host(host: str) -> None:
    """Reject local/private/reserved destinations before every outbound request."""
    try:
        ip = ipaddress.ip_address(host)
        addresses = [ip]
    except ValueError:
        try:
            answers = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
            addresses = list({ipaddress.ip_address(item[4][0]) for item in answers})
        except (socket.gaierror, ValueError):
            raise ScanError("The domain could not be resolved through DNS.")
    if not addresses:
        raise ScanError("The domain has no usable IP address.")
    if any(not (ip.is_global and not ip.is_multicast and not ip.is_unspecified) for ip in addresses):
        raise ScanError("For safety, PhishGuard cannot fetch local, private or reserved network addresses.")

def _fetch_page(start_url: str):
    current = start_url
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    redirects = 0
    response = None
    for _ in range(MAX_REDIRECTS + 1):
        parsed = urlparse(current)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ScanError("The destination or redirect is not a valid HTTP(S) URL.")
        _validate_public_host(parsed.hostname)
        try:
            response = session.get(
                current, timeout=TIMEOUT, allow_redirects=False,
                stream=True, verify=True
            )
        except requests.RequestException as exc:
            raise ScanError(f"Could not safely retrieve the website: {type(exc).__name__}.")
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location or redirects >= MAX_REDIRECTS:
                raise ScanError("The website exceeded the permitted redirect limit.")
            current = urljoin(current, location)
            redirected = urlparse(current)
            if redirected.scheme not in ("http", "https") or not redirected.hostname:
                raise ScanError("The website attempted an unsupported redirect.")
            if redirected.username or redirected.password:
                raise ScanError("The website redirected to a URL containing embedded credentials.")
            try:
                _ = redirected.port
            except ValueError:
                raise ScanError("The website redirected to a URL with an invalid port.")
            redirects += 1
            continue
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            response.close()
            raise ScanError("The destination did not return an HTML page that PhishGuard can inspect.")
        chunks, size = [], 0
        try:
            for chunk in response.iter_content(16_384):
                if not chunk:
                    continue
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ScanError("The webpage is larger than the permitted inspection size.")
                chunks.append(chunk)
        finally:
            response.close()
        return current, b"".join(chunks), redirects, response.status_code
    raise ScanError("Unable to retrieve the website within the redirect limit.")

def _domain_parts(host: str):
    host = (host or "").lower().strip(".")
    try:
        ipaddress.ip_address(host)
        return host, 0
    except ValueError:
        labels = host.split(".")
        return host, max(0, len(labels) - 2)

def extract_features(raw_url: str) -> tuple[dict, dict]:
    """Return ordered model features and safe scan metadata."""
    submitted = _normalise_url(raw_url)
    parsed = urlparse(submitted)
    host = parsed.hostname.lower()
    host_no_www = host[4:] if host.startswith("www.") else host
    try:
        ipaddress.ip_address(host)
        has_ip = -1
    except ValueError:
        has_ip = 1

    _, subdomain_depth = _domain_parts(host_no_www)
    if subdomain_depth <= 1: subdomain = 1
    elif subdomain_depth == 2: subdomain = 0
    else: subdomain = -1

    path_and_query = (parsed.path or "") + (("?" + parsed.query) if parsed.query else "")
    url_len = len(submitted)
    length_feature = 1 if url_len < 54 else (0 if url_len <= 75 else -1)
    is_shortener = -1 if host_no_www in SHORTENERS else 1
    at_symbol = -1 if "@" in submitted else 1
    slash_pos = submitted.find("//", submitted.find("://") + 3)
    double_slash = -1 if slash_pos >= 0 else 1
    prefix_suffix = -1 if "-" in host_no_www else 1
    https_token = -1 if "https" in host_no_www else 1
    try:
        parsed_port = parsed.port
    except ValueError:
        raise ScanError("The URL contains an invalid port number.")
    standard_port = 1 if (parsed_port is None or (parsed.scheme == "https" and parsed_port == 443) or (parsed.scheme == "http" and parsed_port == 80)) else -1

    final_url, body, redirects, http_status = _fetch_page(submitted)
    final_parsed = urlparse(final_url)
    final_host = (final_parsed.hostname or "").lower()
    soup = BeautifulSoup(body, "html.parser")
    tags = soup.find_all(["img", "audio", "video", "source", "script"])
    resources = [tag.get("src") for tag in tags if tag.get("src")]
    external_resources = 0
    for item in resources:
        absolute = urljoin(final_url, item)
        if urlparse(absolute).hostname and urlparse(absolute).hostname.lower() != final_host:
            external_resources += 1
    request_ratio = external_resources / len(resources) if resources else 0
    request_url = 1 if request_ratio < 0.22 else (-1 if request_ratio > 0.61 else 0)

    anchors = [a.get("href") for a in soup.find_all("a") if a.get("href")]
    external_anchors = 0
    for item in anchors:
        absolute = urljoin(final_url, item)
        ahost = urlparse(absolute).hostname
        if not ahost or ahost.lower() != final_host:
            external_anchors += 1
    anchor_ratio = external_anchors / len(anchors) if anchors else 0
    url_anchor = 1 if anchor_ratio < 0.31 else (-1 if anchor_ratio > 0.67 else 0)

    link_tags = soup.find_all(["meta", "script", "link"])
    external_tags = 0
    for tag in link_tags:
        item = tag.get("content") if tag.name == "meta" else tag.get("src") or tag.get("href")
        if item:
            absolute = urljoin(final_url, item)
            thost = urlparse(absolute).hostname
            if thost and thost.lower() != final_host:
                external_tags += 1
    tag_ratio = external_tags / len(link_tags) if link_tags else 0
    links_in_tags = 1 if tag_ratio < 0.17 else (-1 if tag_ratio > 0.81 else 0)

    favicon_feature = 1
    icon = soup.find("link", rel=lambda value: value and "icon" in str(value).lower())
    if icon and icon.get("href"):
        ihost = urlparse(urljoin(final_url, icon["href"])).hostname
        favicon_feature = 1 if not ihost or ihost.lower() == final_host else -1

    forms = soup.find_all("form")
    suspicious_form = False
    for form in forms:
        action = (form.get("action") or "").strip()
        if not action or action.lower() in ("about:blank", "javascript:void(0)"):
            suspicious_form = True
            break
        action_host = urlparse(urljoin(final_url, action)).hostname
        if action_host and action_host.lower() != final_host:
            suspicious_form = True
            break
    sfh = -1 if suspicious_form else 1

    submits_email = -1 if soup.find("form", action=re.compile(r"mailto:", re.I)) else 1
    abnormal_url = 1 if final_host == host else -1
    redirect_feature = 1 if redirects > 1 else 0
    scripts = " ".join(script.get_text(" ", strip=True) for script in soup.find_all("script"))
    inline_handlers = " ".join(str(tag.attrs) for tag in soup.find_all(True))
    mouseover = -1 if re.search(r"onmouseover\s*=", inline_handlers, re.I) and re.search(r"window\.status|status\s*=", scripts + inline_handlers, re.I) else 1
    right_click = -1 if re.search(r"oncontextmenu\s*=", inline_handlers, re.I) or re.search(r"contextmenu", scripts, re.I) else 1
    popup = -1 if re.search(r"window\.open\s*\(", scripts, re.I) else 1
    iframe = -1 if soup.find("iframe") else 1

    # SSL state: valid HTTPS is 1; HTTP is 0; failed HTTPS retrieval is rejected by TLS verification.
    ssl_state = 1 if final_parsed.scheme == "https" else 0

    features = {
        "having_IP_Address": has_ip,
        "URL_Length": length_feature,
        "Shortining_Service": is_shortener,
        "having_At_Symbol": at_symbol,
        "double_slash_redirecting": double_slash,
        "Prefix_Suffix": prefix_suffix,
        "having_Sub_Domain": subdomain,
        "SSLfinal_State": ssl_state,
        "Favicon": favicon_feature,
        "port": standard_port,
        "HTTPS_token": https_token,
        "Request_URL": request_url,
        "URL_of_Anchor": url_anchor,
        "Links_in_tags": links_in_tags,
        "SFH": sfh,
        "Submitting_to_email": submits_email,
        "Abnormal_URL": abnormal_url,
        "Redirect": redirect_feature,
        "on_mouseover": mouseover,
        "RightClick": right_click,
        "popUpWidnow": popup,
        "Iframe": iframe,
    }
    metadata = {
        "submitted_url": submitted,
        "final_url": final_url,
        "redirect_count": redirects,
        "page_title": (soup.title.get_text(" ", strip=True)[:160] if soup.title else "No page title"),
        "http_status": http_status,
        "features_used": len(features),
        "features_not_measured": [
            "Domain_registeration_length", "age_of_domain", "DNSRecord", "web_traffic",
            "Page_Rank", "Google_Index", "Links_pointing_to_page", "Statistical_report"
        ],
    }
    return features, metadata
