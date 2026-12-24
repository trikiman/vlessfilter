#!/usr/bin/env python3
"""Build `subs/allcountry.txt` — the subscription that works from a Russian
residential line.

Why this file exists
--------------------
`refresh.yml` measures every candidate from a GitHub runner (US datacenter) and
`verify-russia.yml` measures through an RU *datacenter* bridge.  Both sit on
the wrong side of TSPU: on 2026-12-24 a Moscow ISP line (Iskratelecom) probed
with xray-core per key gave

    subs/all.txt              1 / 187 alive
    subs/verified-russia.txt  0 / 154 alive

while the same harness passed 48/73 keys of the operator's SecretSub gist and
45/52 keys of the BIN-Network catalog.  So the pipeline optimises for the wrong
side of the border.

What this script does
---------------------
Unions only sources that verify their own keys from inside Russia, per-source
protocol allow-list (measured, not guessed), dedupes by endpoint and writes a
plain URI list.  No measurement happens here — upstream does it and re-publishes
every 20 min - 3 h, and `allcountry.yml` re-runs this script every 30 min.

Measured on the Moscow line, 2026-12-24 (64-key sample per list in probes):
  * BIN-Network/Free-VPN-Configs  catalog/all.txt   ss 27/28, vless 18/23
  * splatedk-web/vless-splate...  subscriptions/vless.txt  ss 22/22, vless 11/72
Credits: BIN Network catalog is CC BY 4.0.
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "subs" / "allcountry.txt"

# (label, url, allowed schemes).  The allow-list is the measurement: a source
# can be solid in one protocol and useless in another.
SOURCES: list[tuple[str, str, set[str]]] = [
    ("BIN-Network catalog",
     "https://raw.githubusercontent.com/BIN-Network/Free-VPN-Configs/main/catalog/all.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("splate vless.txt",
     "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/main/subscriptions/vless.txt",
     {"ss"}),
]

SCHEME_ORDER = {"ss": 0, "vless": 1, "trojan": 2, "vmess": 3}
ENDPOINT_RE = re.compile(r"@([^:/?#]+):(\d+)")


def fetch(url: str, timeout: int = 40) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "vlessfilter-allcountry/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def endpoint(link: str) -> str:
    """host:port of the proxy hop, or '' when the URI cannot be parsed."""
    body = link.split("#", 1)[0]
    m = ENDPOINT_RE.search(body)
    if m:
        return f"{m.group(1)}:{m.group(2)}"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    seen: dict[str, str] = {}
    per_source: list[str] = []
    for label, url, allowed in SOURCES:
        try:
            body = fetch(url)
        except Exception as e:  # noqa: BLE001 — one dead source must not sink the run
            per_source.append(f"{label}: FETCH FAILED ({e})")
            print(f"::warning::allcountry source failed: {label}: {e}", file=sys.stderr)
            continue
        total = kept = 0
        for line in body.splitlines():
            link = line.strip()
            if "://" not in link:
                continue
            scheme = link.split("://", 1)[0].lower()
            if scheme not in allowed:
                continue
            total += 1
            bare = link.split("#", 1)[0]  # remarks differ per upstream; drop them
            ep = endpoint(bare)
            if not ep:
                continue
            # Dedupe on the full config, not on host:port — several upstream
            # lines reuse one host with a different cipher/password (the
            # splate SS list puts 22 links on 10 endpoints), and only one of
            # them may be the live credential.
            if bare in seen:
                continue
            seen[bare] = bare
            kept += 1
        per_source.append(f"{label}: {kept} kept / {total} lines")

    if not seen:
        print("no configs collected — refusing to overwrite", file=sys.stderr)
        return 1

    def sort_key(l: str):
        scheme = l.split("://", 1)[0].lower()
        return (SCHEME_ORDER.get(scheme, 9), endpoint(l))

    out = "\n".join(sorted(seen.values(), key=sort_key)) + "\n"
    if not a.dry_run:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(out, encoding="utf-8")

    print("allcountry sources:")
    for line in per_source:
        print("  " + line)
    print(f"allcountry: {len(seen)} unique configs -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
