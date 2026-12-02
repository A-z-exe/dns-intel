import subprocess
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


@dataclass
class WhoisResult:
    domain: str
    timestamp: str
    registrar: Optional[str] = None
    created_date: Optional[str] = None
    expiry_date: Optional[str] = None
    updated_date: Optional[str] = None
    nameservers: List[str] = field(default_factory=list)
    status: Optional[str] = None
    error: Optional[str] = None


def _query_whois_python(domain: str) -> Optional[dict]:
    try:
        import whois
        w = whois.whois(domain)
        return {
            "registrar": w.registrar,
            "created_date": w.creation_date,
            "expiry_date": w.expiration_date,
            "updated_date": w.updated_date,
            "nameservers": w.nameservers,
            "status": w.status,
        }
    except Exception:
        return None


def _query_whois_subprocess(domain: str) -> Optional[dict]:
    try:
        result = subprocess.run(
            ["whois", domain],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode != 0:
            return None
        text = result.stdout
        info = {}
        for line in text.splitlines():
            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip().lower()
                value = value.strip()
                if not value:
                    continue
                if key in ("registrar",):
                    info["registrar"] = value
                elif key in ("creation date", "created date", "created", "registered on"):
                    info["created_date"] = value
                elif key in ("expiration date", "expiry date", "expires", "registry expiry date"):
                    info["expiry_date"] = value
                elif key in ("updated date", "last updated", "changed"):
                    info["updated_date"] = value
                elif key in ("name server", "nameserver", "nserver"):
                    ns = info.setdefault("nameservers", [])
                    if isinstance(ns, list):
                        ns.append(value)
                elif key in ("status",):
                    info["status"] = value
        return info if info else None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def whois_lookup(domain: str) -> WhoisResult:
    result = WhoisResult(
        domain=domain,
        timestamp=datetime.utcnow().isoformat(),
    )
    try:
        # Try python-whois first
        info = _query_whois_python(domain)
        if info is None:
            # Fall back to system whois command
            info = _query_whois_subprocess(domain)
        if info:
            result.registrar = info.get("registrar")
            cd = info.get("created_date")
            result.created_date = cd.strftime("%Y-%m-%d %H:%M:%S") if hasattr(cd, "strftime") else str(cd)
            ed = info.get("expiry_date")
            result.expiry_date = ed.strftime("%Y-%m-%d %H:%M:%S") if hasattr(ed, "strftime") else str(ed)
            ud = info.get("updated_date")
            result.updated_date = ud.strftime("%Y-%m-%d %H:%M:%S") if hasattr(ud, "strftime") else str(ud)
            ns = info.get("nameservers")
            if isinstance(ns, list):
                result.nameservers = [str(n) for n in ns]
            elif isinstance(ns, str):
                result.nameservers = [ns]
            result.status = info.get("status")
    except Exception as e:
        result.error = str(e)

    return result
