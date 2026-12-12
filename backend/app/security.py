import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse


def canonicalize_url(url: str) -> str:
    try:
        parsed = urlparse(str(url).strip())
        query = urlencode([(k, v) for k, v in parse_qsl(parsed.query) if not k.lower().startswith(("utm_", "fbclid", "gclid"))])
        host = (parsed.hostname or "").lower().removeprefix("www.")
        port = f":{parsed.port}" if parsed.port and parsed.port not in (80, 443) else ""
        return urlunparse((parsed.scheme.lower(), host + port, parsed.path.rstrip("/") or "/", "", query, ""))
    except (ValueError, TypeError):
        return str(url).strip()


def is_safe_public_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
            return False
        addresses = socket.getaddrinfo(host, None)
        return all(not (ip := ipaddress.ip_address(item[4][0])).is_private and not ip.is_loopback and not ip.is_link_local and not ip.is_reserved for item in addresses)
    except (ValueError, OSError):
        return False


def validate_redirect(base_url: str, next_url: str) -> bool:
    return is_safe_public_url(urljoin(base_url, next_url))
