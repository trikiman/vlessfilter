# VlessFilter Results

Auto-curated top 3 fastest proxy keys per country, refreshed automatically. Multi-protocol: VLESS / VMess / Trojan / Shadowsocks.

## How to use

Pick the protocol your client supports best. Each has its own subscription URLs:

### VLESS

All VLESS countries (single subscription):

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/vless/all.txt
```

Specific country:

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/vless/<CC>.txt
```

Rotating exits: `subs/vless/rotating.txt` (0 configs)

### VMESS

All VMESS countries (single subscription):

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/vmess/all.txt
```

Specific country:

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/vmess/<CC>.txt
```

Rotating exits: `subs/vmess/rotating.txt` (0 configs)

### TROJAN

All TROJAN countries (single subscription):

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/trojan/all.txt
```

Specific country:

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/trojan/<CC>.txt
```

Rotating exits: `subs/trojan/rotating.txt` (0 configs)

### SS

All SS countries (single subscription):

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/ss/all.txt
```

Specific country:

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/ss/<CC>.txt
```

Rotating exits: `subs/ss/rotating.txt` (0 configs)

### All protocols combined (one URL → everything)

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/all.txt
```

Specific country across all protocols:

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/<CC>.txt
```

Rotating exits (all protocols): `subs/rotating.txt`

### Russia-usable subscription (allcountry)

Built only from sources that verify their keys from inside Russia, refreshed every 30 min. The lists above are measured from a GitHub runner and are largely dead behind TSPU; this one is not.

```
https://raw.githubusercontent.com/trikiman/vlessfilter/main/subs/allcountry.txt
```

## Stability filter

Many public configs route through proxy chains, load balancers, or Cloudflare Workers — these have **rotating exit countries** (e.g., one connection lands in Sweden, the next in India). Tagging them with a single country would be misleading.

Each config's full test history is checked:
- **Stable** (always exits same country) → published in `subs/<protocol>/<CC>.txt` with that country code
- **Rotating** (varies across tests, OR is a `*.workers.dev` / `*.pages.dev` host) → published in `subs/<protocol>/rotating.txt` with `🌐 ROTATING` label
- **Dead** → not published

## Install

VlessFilter is a single Go binary. Two install paths, pick whichever:

### Option 1: `go install` (requires Go 1.26+)

```bash
go install github.com/trikiman/vlessfilter/cmd/vlessfilter@latest
```
Binary lands in `$GOPATH/bin` (or `$HOME/go/bin`). Make sure that's on your `$PATH`.

### Option 2: From source

```bash
git clone https://github.com/trikiman/vlessfilter.git
cd vlessfilter
go build -o bin/vlessfilter ./cmd/vlessfilter
```

### Verify it works

```bash
vlessfilter --help
# Quick smoke run against the default sources (writes ./subs/ + ./README.md):
vlessfilter run --threads1 50 --threads2 5 --limit 30 --budget-min 5
ls subs/
```

### Configuration

Edit `sources.yaml` to add or remove subscription sources. See comments in the file for the schema.

## Off-PC Deployment

Run the pipeline without using your own computer. The **primary, recommended path is GitHub Actions** (Option A) — free, fully automated, always-on, and already shipped in this repo (`.github/workflows/refresh.yml`). The other options are optional manual fallbacks.

### What each run does

1. **Stage 1 — alive/handshake check.** High-concurrency TLS handshake against the pool; dead keys are dropped.
2. **Stage 2 — speed connection test.** Survivors get a real-proxy speedtest, run 3 separate times, to measure throughput (Mbps) and latency (ms).
3. **Pre-publish probe.** Top-3-per-country selections are re-tested right before publishing so stale/dead keys never reach the results.

Results appear in `README.md` (per-country latency + median speed table) and `all-results.csv` (full raw results).

### Option A: GitHub Actions (PRIMARY — recommended)

**Cost:** $0 (public repos get unlimited Actions minutes). **Setup:** ~5 min. **Always-on:** yes.

1. Create a GitHub account (any throwaway email; no card needed for free-tier Actions on public repos).
2. **Fork** `https://github.com/trikiman/vlessfilter`.
3. Generate a PAT (Settings → Developer settings → Fine-grained tokens): repository access = your results repo, Permissions → Contents = **Read and write**.
4. In the repo: Settings → Secrets and variables → Actions → new secret `PUSH_TOKEN` = the PAT.
5. Enable Actions: Settings → Actions → General → Allow all.
6. Trigger the first run: Actions tab → **refresh** workflow → Run workflow.

`refresh.yml` runs every 4 hours, does the full alive-check + speed test, and commits fresh results — no involvement from your machine.

### Option B: h2.nexus 15-minute ephemeral VPS (manual fallback, no signup)

Free 15-min VPS (4 CPU / 8 GB / 1 Gbps), no account. Generate a PAT (as in Option A), open <https://h2.nexus/cli>, pick Debian 11, then in the web console run:

```bash
curl -sSL https://raw.githubusercontent.com/trikiman/vlessfilter/main/scripts/h2-quick.sh | bash -s -- ghp_xxx
```

Results push automatically; the VM auto-deletes at 15 min. Manual trigger only (no schedule), reduced run scope to fit the window.

### Option C: Termux on Android (manual fallback)

Install Termux from F-Droid, then:

```bash
pkg update && pkg upgrade -y
pkg install -y golang git curl
curl -sSL https://raw.githubusercontent.com/trikiman/vlessfilter/main/scripts/install-always-on.sh | bash -s -- github_pat_xxx
```

cron may fail under Termux — use `termux-job-scheduler --period-ms 21600000 --script $HOME/.vlessfilter/refresh.sh` (6h). Keep the phone charging and out of deep sleep for a full run.

### Which to pick

| Your situation | Pick |
|----------------|------|
| Fully autonomous, always-on, zero maintenance | **Option A** (GitHub Actions) — default |
| One-off manual refresh, no account | **Option B** (h2.nexus) |
| Only a phone available | **Option C** (Termux) |

> Note: the earlier 2Z2 Cloud Labs VPS runbook is retired (the service shut down). GitHub Actions is the recommended replacement.

## VLESS — top 3 per country (stable only)

| Country | Top latency (ms) | Median speed (Mbps) | Keys |
|---------|------------------|---------------------|------|
| 🇦🇹 AT | 721 | 21.0 | 1 |
| 🇨🇦 CA | 220 | 126.4 | 1 |
| 🇨🇭 CH | 465 | 42.7 | 2 |
| 🇩🇪 DE | 449 | 53.0 | 3 |
| 🇪🇸 ES | 422 | 50.0 | 3 |
| 🇫🇮 FI | 538 | 43.6 | 3 |
| 🇫🇷 FR | 407 | 58.4 | 3 |
| 🇬🇧 GB | 435 | 31.5 | 2 |
| 🇭🇰 HK | 759 | 17.0 | 2 |
| 🇮🇳 IN | 1198 | 21.2 | 1 |
| 🇮🇹 IT | 676 | 28.5 | 1 |
| 🇯🇵 JP | 600 | 40.6 | 2 |
| 🇱🇻 LV | 668 | 20.4 | 1 |
| 🇳🇱 NL | 448 | 54.6 | 3 |
| 🇵🇱 PL | 620 | 22.9 | 1 |
| 🇵🇹 PT | 443 | 52.3 | 1 |
| 🇸🇪 SE | 504 | 36.1 | 2 |
| 🇸🇬 SG | 882 | 20.2 | 3 |
| 🇹🇷 TR | 779 | 32.7 | 1 |
| 🇺🇸 US | 37 | 275.4 | 3 |

**Rotating-exit pool:** 0 configs in `subs/vless/rotating.txt`

## VMESS — top 3 per country (stable only)

| Country | Top latency (ms) | Median speed (Mbps) | Keys |
|---------|------------------|---------------------|------|
| 🇦🇹 AT | 570 | 31.1 | 2 |
| 🇦🇺 AU | 737 | 31.6 | 1 |
| 🇧🇪 BE | 438 | 57.2 | 3 |
| 🇧🇷 BR | 552 | 42.2 | 3 |
| 🇨🇦 CA | 67 | 178.6 | 3 |
| 🇨🇭 CH | 461 | 22.6 | 3 |
| 🇨🇱 CL | 532 | 47.6 | 1 |
| 🇨🇴 CO | 349 | 32.1 | 1 |
| 🇩🇪 DE | 419 | 59.2 | 3 |
| 🇩🇰 DK | 419 | 59.1 | 2 |
| 🇪🇸 ES | 440 | 27.5 | 3 |
| 🇫🇮 FI | 497 | 34.1 | 2 |
| 🇫🇷 FR | 417 | 58.0 | 3 |
| 🇬🇧 GB | 373 | 64.5 | 3 |
| 🇬🇷 GR | 624 | 40.1 | 2 |
| 🇭🇰 HK | 751 | 30.7 | 3 |
| 🇭🇺 HU | 548 | 22.0 | 1 |
| 🇮🇪 IE | 516 | 21.3 | 1 |
| 🇮🇱 IL | 565 | 40.8 | 2 |
| 🇮🇹 IT | 465 | 50.2 | 3 |
| 🇯🇵 JP | 445 | 39.1 | 3 |
| 🇰🇷 KR | 663 | 37.0 | 3 |
| 🇲🇽 MX | 188 | 64.6 | 3 |
| 🇲🇾 MY | 975 | 25.4 | 2 |
| 🇳🇬 NG | 1095 | 30.0 | 1 |
| 🇳🇱 NL | 420 | 24.3 | 3 |
| 🇳🇴 NO | 767 | 38.8 | 1 |
| 🇳🇿 NZ | 755 | 30.7 | 3 |
| 🇵🇱 PL | 467 | 50.8 | 2 |
| 🇵🇹 PT | 546 | 47.0 | 1 |
| 🇷🇴 RO | 522 | 23.0 | 2 |
| 🇸🇪 SE | 575 | 41.2 | 3 |
| 🇸🇬 SG | 789 | 31.1 | 3 |
| 🇹🇭 TH | 932 | 24.7 | 1 |
| 🇺🇦 UA | 615 | 19.3 | 1 |
| 🇺🇸 US | 24 | 257.3 | 3 |
| 🇿🇦 ZA | 950 | 25.5 | 3 |

**Rotating-exit pool:** 0 configs in `subs/vmess/rotating.txt`

## TROJAN — top 3 per country (stable only)

| Country | Top latency (ms) | Median speed (Mbps) | Keys |
|---------|------------------|---------------------|------|
| 🇸🇬 SG | 798 | 30.0 | 1 |

**Rotating-exit pool:** 0 configs in `subs/trojan/rotating.txt`

## SS — top 3 per country (stable only)

| Country | Top latency (ms) | Median speed (Mbps) | Keys |
|---------|------------------|---------------------|------|
| 🇦🇹 AT | 522 | 36.8 | 3 |
| 🇦🇺 AU | 435 | 46.0 | 1 |
| 🇧🇪 BE | 432 | 47.4 | 3 |
| 🇧🇷 BR | 487 | 40.1 | 3 |
| 🇨🇦 CA | 189 | 101.7 | 3 |
| 🇨🇭 CH | 444 | 38.0 | 3 |
| 🇩🇪 DE | 408 | 47.2 | 3 |
| 🇪🇸 ES | 429 | 45.0 | 3 |
| 🇫🇷 FR | 410 | 44.1 | 3 |
| 🇬🇧 GB | 382 | 50.1 | 3 |
| 🇭🇰 HK | 487 | 39.0 | 2 |
| 🇮🇱 IL | 506 | 37.6 | 1 |
| 🇮🇸 IS | 634 | 32.0 | 1 |
| 🇮🇹 IT | 450 | 44.1 | 3 |
| 🇯🇵 JP | 334 | 54.8 | 3 |
| 🇰🇷 KR | 396 | 48.9 | 3 |
| 🇲🇽 MX | 150 | 124.6 | 1 |
| 🇲🇾 MY | 600 | 32.8 | 1 |
| 🇳🇬 NG | 695 | 25.6 | 2 |
| 🇳🇱 NL | 404 | 45.8 | 3 |
| 🇳🇿 NZ | 422 | 46.0 | 1 |
| 🇵🇪 PE | 544 | 43.3 | 1 |
| 🇵🇱 PL | 486 | 32.5 | 2 |
| 🇵🇹 PT | 464 | 36.4 | 2 |
| 🇷🇴 RO | 522 | 30.0 | 2 |
| 🇸🇪 SE | 465 | 41.8 | 3 |
| 🇸🇬 SG | 527 | 36.5 | 3 |
| 🇹🇷 TR | 530 | 37.2 | 1 |
| 🇺🇦 UA | 712 | 12.9 | 1 |
| 🇺🇸 US | 34 | 536.9 | 3 |
| 🇻🇳 VN | 816 | 14.0 | 1 |

**Rotating-exit pool:** 0 configs in `subs/ss/rotating.txt`

_Generated by [vlessfilter](https://github.com/trikiman/vlessfilter). Source list: `sources.yaml`._

<!-- last-tested: 2027-01-01T20:02:57Z -->
