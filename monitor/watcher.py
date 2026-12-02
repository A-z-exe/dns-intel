import time
import sys
import os
from dataclasses import asdict
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.dns_lookup import dns_lookup
from core.cert_transparency import cert_search
from core.subdomain_enum import subdomain_enum
from core.whois_lookup import whois_lookup
from storage.db import save_result, compare_results
from monitor.alerts import alert_changes, send_telegram


def watch(domain: str, interval: int = 3600, scan_type: str = "dns"):
    print(f"👁️  Watching: {domain}")
    print(f"⏱️  Interval: every {interval} seconds")
    print(f"📡  Scan type: {scan_type}")
    print(f"🕐  Started at: {datetime.utcnow().isoformat()}")
    print("─" * 50)

    send_telegram(f"👁️ *DNS Monitor Started*\n🌐 Domain: `{domain}`\n⏱️ Interval: {interval}s\n📡 Type: {scan_type}")

    while True:
        try:
            ts = datetime.utcnow().strftime('%H:%M:%S')
            print(f"\n[{ts}] Scanning {domain}...")

            if scan_type == "dns":
                result = dns_lookup(domain)
                save_result(domain, "dns", asdict(result))

            elif scan_type == "subdomains":
                result = subdomain_enum(domain)
                save_result(domain, "subdomains", asdict(result))

            elif scan_type == "cert":
                result = cert_search(domain)
                save_result(domain, "cert", asdict(result))

            elif scan_type == "txt_records":
                result = dns_lookup(domain, record_types=["TXT"])
                save_result(domain, "txt_records", asdict(result))

            elif scan_type == "cert_expiry":
                result = cert_search(domain)
                save_result(domain, "cert_expiry", asdict(result))
                _check_cert_expiry(domain, result)

            elif scan_type == "whois_expiry":
                result = whois_lookup(domain)
                save_result(domain, "whois_expiry", asdict(result))
                _check_whois_expiry(domain, result)

            else:
                result = dns_lookup(domain)
                save_result(domain, "dns", asdict(result))

            changes = compare_results(domain, scan_type)
            if changes:
                if changes["added"] or changes["removed"]:
                    print(f"  ⚠️  Changes detected!")
                    print(f"  Added   : {changes['added']}")
                    print(f"  Removed : {changes['removed']}")
                    alert_changes(domain, changes)
                else:
                    print(f"  ✅ No changes.")
            else:
                print(f"  📝 First snapshot saved.")

        except KeyboardInterrupt:
            print("\n\n🛑 Monitor stopped.")
            send_telegram(f"🛑 *DNS Monitor Stopped*\n🌐 Domain: `{domain}`")
            break
        except Exception as e:
            print(f"  ❌ Error: {e}")

        print(f"  💤 Next scan in {interval}s...")
        time.sleep(interval)


def _check_cert_expiry(domain: str, result):
    if result.error or not result.certificates:
        return
    for cert in result.certificates:
        not_after = cert.not_after
        try:
            expiry = datetime.strptime(not_after, "%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            continue
        days_left = (expiry - datetime.utcnow()).days
        if 0 < days_left <= 30:
            msg = f"⚠️  Cert expiry warning for {domain}: expires in {days_left} days ({not_after})"
            print(f"  {msg}")
            send_telegram(f"⚠️ *Cert Expiry Warning*\n🌐 Domain: `{domain}`\n📅 Expires: `{not_after}`\n⏳ Days left: {days_left}")


def _check_whois_expiry(domain: str, result):
    if result.error or not result.expiry_date:
        return
    try:
        expiry_str = result.expiry_date
        if hasattr(expiry_str, 'day'):
            expiry = expiry_str
        else:
            expiry = datetime.strptime(expiry_str.split()[0], "%Y-%m-%d")
    except (ValueError, IndexError):
        return
    days_left = (expiry - datetime.utcnow()).days
    if 0 < days_left <= 30:
        msg = f"⚠️  WHOIS expiry warning for {domain}: expires in {days_left} days ({result.expiry_date})"
        print(f"  {msg}")
        send_telegram(f"⚠️ *WHOIS Expiry Warning*\n🌐 Domain: `{domain}`\n📅 Expires: `{result.expiry_date}`\n⏳ Days left: {days_left}")
