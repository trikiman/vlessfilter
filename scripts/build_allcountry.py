#!/usr/bin/env python3
"""Build `subs/allcountry.txt` — the subscription that works from a Russian
residential line, with human-readable labels.

Why this file exists
--------------------
`refresh.yml` measures every candidate from a GitHub runner (US datacenter) and
`verify-russia.yml` through an RU *datacenter* bridge.  Both sit on the wrong
side of TSPU: on 2026-12-24 a Moscow ISP line probed with xray-core per key gave

    subs/all.txt              1 / 187 alive
    subs/verified-russia.txt  0 / 154 alive

while the same harness passed 48/73 keys of the operator's SecretSub gist and
45/52 keys of the BIN-Network catalog.  So this list unions only sources that
verify their own keys from inside Russia.

Two modes
---------
* default (CI, no measuring): union of the sources, geo from the exit host IP
  (ip-api.com batch), label `🇩🇪 Germany · vless · ✓ BIN 06:13Z`, sorted by
  country then host.
* `--probes probe.json` (local, from ru_probe_vless.py + enrich_alive_geo.py):
  keeps only keys that answered from the operator's line, label carries the
  measured delay `🇩🇪 Germany · 87 ms · vless`, sorted by country then delay.
  This is what the "allcountry" gist holds.

Measured on the Moscow line, 2026-12-24 (whole files where noted):
  * BIN-Network/Free-VPN-Configs  catalog/all.txt       ss 27/28, vless 18/23
  * splatedk-web/vless-splate...  subscriptions/vless.txt  ss 22/22, vless 11/72
  * igareck / morpheus / sabkivpn / grisha / andreew / splate-whitelist: 13/3250
Credits: BIN Network catalog is CC BY 4.0.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "subs" / "allcountry.txt"

# (label, url, allowed schemes).  The allow-list is the measurement: a source
# can be solid in one protocol and useless in another.
SOURCES: list[tuple[str, str, set[str]]] = [
    ("BIN",
     "https://raw.githubusercontent.com/BIN-Network/Free-VPN-Configs/main/catalog/all.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("splate",
     "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/main/subscriptions/vless.txt",
     {"ss", "vless"}),
    # same repo, the "AI (Gemini + ChatGPT)" bundle — probed 24/34 alive from
    # the Moscow line on 2026-12-25 (ss 26 + vless 8)
    ("splate-ai",
     "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/main/subscriptions/ai.txt",
     {"ss", "vless", "vmess", "trojan"}),
    # 0xRadikal daily top-100: 3/100 alive on the same probe — cheap to add
    ("0xradikal",
     "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/top100.txt",
     {"ss", "vless", "vmess", "trojan"}),
    # --- repos discovered by the 2026-12-25 sweep of 587 new GitHub repos
    # (created after 2026-06-01); full-file probe from the Moscow line ---
    ("tjtamx",                      # 10/26 alive (ss)
     "https://raw.githubusercontent.com/ChieftainDisconnect/tjtamx/main/catalog/all.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("crhopper",                    # 17/49 alive (ss 15, vless 2)
     "https://raw.githubusercontent.com/Agumuzi/crhopper/main/CR-Hopper.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("v2rayagsub",                  # 20/60 alive (vless!) — 33%
     "https://raw.githubusercontent.com/alireza-spec/V2rayAGsub/main/sub.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("mikasa-sub",                  # 15/100 alive (ss)
     "https://raw.githubusercontent.com/Mikasa8051/v2ray-auto-sub/main/sub.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("nichecer",                    # 8/61 alive (vless 3, ss 5)
     "https://raw.githubusercontent.com/nichecer/v2ray-node-share/main/sub.txt",
     {"ss", "vless", "vmess", "trojan"}),
    ("proxyrift",                   # 9/156 alive (vless 5, ss 4)
     "https://raw.githubusercontent.com/rekt0ro/ProxyRift/main/subscriptions/light.txt",
     {"ss", "vless", "vmess", "trojan"}),
]

VERIFIED_RE = re.compile(r"(BIN\s*✓\s*verified)\s+(\d{2}\.\d{2})\s+(\d{2}:\d{2})", re.I)
FAILED_SOURCES: list[str] = []
STAMP: str = ""  # local time of the measurement, e.g. "18:03"; set by the caller
ENDPOINT_RE = re.compile(r"@([^:/?#]+):(\d+)")


CACHE_PATH = Path(os.environ.get("ALLCOUNTRY_CACHE", "")) if os.environ.get("ALLCOUNTRY_CACHE") else None


def _cache_load() -> dict:
    if not CACHE_PATH or not CACHE_PATH.is_file():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _cache_save(cache: dict) -> None:
    if not CACHE_PATH:
        return
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def fetch(url: str, timeout: int = 40) -> str:
    """GET a source list.  raw.githubusercontent answers 503 "Backend.max_conn
    reached" when several fetches overlap from one IP, so retry with a pause,
    then fall back to the last good copy kept in ALLCOUNTRY_CACHE."""
    req = urllib.request.Request(url, headers={"User-Agent": "vlessfilter-allcountry/1.1"})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
            cache = _cache_load()
            cache[url] = {"ts": int(time.time()), "body": body[:4_000_000]}
            _cache_save(cache)
            return body
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (attempt + 1))
    cached = _cache_load().get(url)
    if cached and int(time.time()) - cached.get("ts", 0) < 12 * 3600:
        print(f"::warning::using cached copy for {url} (age "
              f"{(int(time.time()) - cached['ts']) // 60} min)", file=sys.stderr)
        return cached["body"]
    raise last  # type: ignore[misc]


def decode_body(body: str) -> str:
    """Subscriptions often ship as base64 (splate, mikasa, nichecer)."""
    if "://" in body[:4000]:
        return body
    import base64
    raw = "".join(body.split())
    try:
        dec = base64.b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return body
    return dec if "://" in dec else body


def endpoint(link: str) -> str:
    """host:port of the proxy hop, or '' when the URI cannot be parsed."""
    body = link.split("#", 1)[0]
    m = ENDPOINT_RE.search(body)
    if m:
        return f"{m.group(1)}:{m.group(2)}"
    return ""


def host_only(link: str) -> str:
    ep = endpoint(link)
    return ep.rsplit(":", 1)[0] if ep else ""


def flag(cc: str) -> str:
    cc = (cc or "").upper()
    if len(cc) != 2 or not cc.isalpha():
        return "🏳"
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc)


def geo_batch(hosts: list[str]) -> dict[str, tuple[str, str]]:
    """ip-api.com batch lookup (<=100 per request) -> {host: (cc, country)}."""
    out: dict[str, tuple[str, str]] = {}
    hosts = [h for h in dict.fromkeys(hosts) if h]
    for i in range(0, len(hosts), 100):
        chunk = hosts[i:i + 100]
        body = json.dumps([{"query": h, "fields": "status,country,countryCode,query"}
                           for h in chunk]).encode()
        req = urllib.request.Request("http://ip-api.com/batch", data=body,
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": "vlessfilter-allcountry/1.1"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 - geo is decoration, not the filter
            print(f"::warning::ip-api batch failed: {e}", file=sys.stderr)
            continue
        for row in data:
            if row.get("status") == "success":
                out[row.get("query", "")] = (row.get("countryCode", ""), row.get("country", ""))
    return out


def upstream_tag(label: str, raw: str) -> str:
    m = VERIFIED_RE.search(raw)
    if m:
        return f"✓ {label} {m.group(3)}Z"
    return f"✓ {label}"


def build_from_probes(probes_path: str) -> list[dict]:
    rows = json.load(open(probes_path, encoding="utf-8"))
    out, seen = [], set()
    for r in rows:
        if r.get("delay_ms", -1) <= 0:
            continue
        bare = r["link"].split("#", 1)[0]
        if bare in seen:
            continue
        seen.add(bare)
        cc = (r.get("geo") or "").upper()
        if cc in ("", "??"):
            cc, name = "", "Unknown"
        else:
            name = r.get("country") or cc
        out.append({"bare": bare, "cc": cc, "name": name,
                    "delay": r["delay_ms"], "scheme": r["scheme"], "tag": ""})
    return out


def build_from_sources() -> list[dict]:
    hosts, per_source = [], []
    for label, url, allowed in SOURCES:
        try:
            body = fetch(url)
        except Exception as e:  # noqa: BLE001 - one dead source must not sink the run
            FAILED_SOURCES.append(label)
            print(f"::warning::allcountry source failed: {label}: {e}", file=sys.stderr)
            continue
        kept = 0
        for line in decode_body(body).splitlines():
            link = line.strip()
            if "://" not in link:
                continue
            scheme = link.split("://", 1)[0].lower()
            if scheme not in allowed:
                continue
            bare = link.split("#", 1)[0]
            if not endpoint(bare):
                continue
            raw = urllib.parse.unquote(link.split("#", 1)[1]) if "#" in link else ""
            per_source.append({"bare": bare, "scheme": scheme, "label": label,
                               "tag": upstream_tag(label, raw)})
            hosts.append(host_only(bare))
            kept += 1
        print(f"  {label}: {kept} links")
    geo = geo_batch(hosts)

    # Dedupe on the full config, not on host:port — several upstream lines
    # reuse one host with a different cipher/password (splate puts 22 SS links
    # on 10 endpoints), and only one of them may be the live credential.
    out, seen = [], set()
    for row in per_source:
        key = row["bare"]
        if key in seen:
            continue
        seen.add(key)
        cc, name = geo.get(host_only(row["bare"]), ("", ""))
        out.append({"bare": key, "cc": cc, "name": name or "Unknown", "delay": 0,
                    "scheme": row["scheme"], "tag": row["tag"]})
    return out


def render(items: list[dict]) -> str:
    # sort: country name, then measured delay (or host when unmeasured)
    items = sorted(items, key=lambda x: (x["name"] in ("", "?", "??", "Unknown") and "~" or x["name"],
                                         x["delay"] or 10 ** 9, x["bare"]))
    lines = []
    for i in items:
        parts = [f"{flag(i['cc'])} {i['cc']} {i['name']}".strip() if i["cc"] else f"🏳 {i['name']}"]
        if i["delay"]:
            parts.append(f"{i['delay']} ms")
        parts.append(i["scheme"])
        tag = i.get("tag") or (f"✓ {STAMP}" if STAMP else "")
        if tag:
            parts.append(tag)
        lines.append(i["bare"] + "#" + urllib.parse.quote(" · ".join(parts)))
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--probes", help="probe json from ru_probe_vless.py (+geo)")
    a = ap.parse_args()

    items = build_from_probes(a.probes) if a.probes else build_from_sources()
    if not a.probes and FAILED_SOURCES:
        print(f"allcountry: source(s) failed: {', '.join(FAILED_SOURCES)} — "
              "refusing to overwrite", file=sys.stderr)
        return 1
    if not items:
        print("no configs collected — refusing to overwrite", file=sys.stderr)
        return 1
    text = render(items)
    if not a.dry_run:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")

    cc: dict[str, int] = {}
    for i in items:
        cc[i["cc"] or "??"] = cc.get(i["cc"] or "??", 0) + 1
    print(f"allcountry: {len(items)} configs, {len(cc)} countries -> {a.out}")
    print("  " + ", ".join(f"{k}:{v}" for k, v in sorted(cc.items(), key=lambda t: -t[1])[:20]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
