#!/usr/bin/env python3
"""Read a Solana mint and its DEX Screener pools. Python 3.9+, standard library.

Run: python -B scripts/inspect_mint.py <exact-base58-mint>
Exit 0 = usable reads, 1 = incomplete or unavailable, 2 = invalid input.
An "ok" result describes data availability only. It cannot establish safety.
"""

import http.client
import json
import math
import re
import sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


DEX = "api.dexscreener.com"
RPC = "api.mainnet.solana.com"
TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
WINDOWS = ("m5", "h1", "h6", "h24")
MAX_BYTES = 2 * 1024 * 1024
MAX_HTTP_AGE = 60  # Local cutoff, never a guarantee of market freshness.


class Unavailable(Exception):
    """Only fixed diagnostic strings and numeric status codes reach the report."""


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def public_key(value):
    if not isinstance(value, str) or not 32 <= len(value) <= 44:
        return False
    number = 0
    for char in value:
        digit = BASE58.find(char)
        if digit < 0:
            return False
        number = 58 * number + digit
    leading_zero_bytes = len(value) - len(value.lstrip("1"))
    return leading_zero_bytes + (number.bit_length() + 7) // 8 == 32


def check_age(headers):
    """Check transport age only. Pair creation time is unrelated to quote age."""
    try:
        date = parsedate_to_datetime(headers.get("Date", ""))
        seconds = (datetime.now(timezone.utc) - date).total_seconds()
        age = int(headers.get("Age", "0"))
        expiry = re.search(r"(?:^|,)\s*max-age=(\d+)", headers.get("Cache-Control", ""), re.I)
        limit = min(MAX_HTTP_AGE, int(expiry[1])) if expiry else MAX_HTTP_AGE
    except (TypeError, ValueError, OverflowError):
        raise Unavailable("Missing or invalid HTTP freshness metadata.")
    if seconds < -MAX_HTTP_AGE or age < 0:
        raise Unavailable("HTTP clock or cache age is inconsistent.")
    # Age and Date can reflect the same cache residence time.
    elapsed = max(age, int(seconds))
    if elapsed >= MAX_HTTP_AGE or (limit and elapsed >= limit) or (not limit and age):
        raise Unavailable("Stale HTTP response. Discarded the snapshot.")
    return elapsed


def fetch(host, mint):
    # HTTPSConnection does not follow redirects. No URL or credentials from the CLI.
    if host == DEX:
        path, body = "/token-pairs/v1/solana/" + mint, None
    elif host == RPC:
        path = "/"
        body = json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
            "params": [mint, {"encoding": "jsonParsed", "commitment": "finalized"}],
        })
    else:
        raise Unavailable("Unsupported source.")
    connection = http.client.HTTPSConnection(host, timeout=8)
    try:
        headers = {"Accept": "application/json", "User-Agent": "Wickline/1.0"}
        if body:
            headers["Content-Type"] = "application/json"
        connection.request("POST" if body else "GET", path, body, headers)
        with connection.getresponse() as response:
            if response.status != 200:
                raise Unavailable(f"HTTP {response.status}. No data accepted.")
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise Unavailable("Response exceeded the size limit.")
            return json.loads(raw), check_age(response.headers)
    finally:
        connection.close()


def obj(value):
    return value if isinstance(value, dict) else {}


def number(value, signed=False):
    if type(value) in (int, float) and math.isfinite(value) and (signed or value >= 0):
        return value
    return None


def identifier(value):
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        return value
    return None


def pool_summary(pair):
    # Keep decimal strings for very small prices. Never emit token metadata or URLs.
    price = pair.get("priceUsd")
    if not (isinstance(price, str) and re.fullmatch(r"\d{1,40}(?:\.\d{1,80})?", price, re.ASCII)
            and float(price) > 0):
        price = None
    return {
        "pair_address": pair["pairAddress"],
        "dex_id": identifier(pair.get("dexId")),
        "quote_mint": pair["quoteToken"]["address"],
        "liquidity_usd": number(obj(pair.get("liquidity")).get("usd")),
        "price_usd": price,
        "volume_usd": {w: number(obj(pair.get("volume")).get(w)) for w in WINDOWS},
        "price_change_pct": {w: number(obj(pair.get("priceChange")).get(w), True) for w in WINDOWS},
    }


def parse_market(payload, mint):
    if not isinstance(payload, list):
        raise Unavailable("Unsupported DEX Screener response.")
    pools = {}
    for row in payload:
        pair = obj(row)
        address = pair.get("pairAddress")
        quote = obj(pair.get("quoteToken")).get("address")
        if (pair.get("chainId") == "solana" and obj(pair.get("baseToken")).get("address") == mint
                and public_key(address) and public_key(quote) and quote != mint):
            pools.setdefault(address, pool_summary(pair))
    if not pools:
        raise Unavailable("No supported Solana pools with this exact base mint.")
    eligible = [p for p in pools.values() if (p["liquidity_usd"] or 0) > 0]
    if not eligible:
        raise Unavailable("No matching pool reported positive USD liquidity.")
    eligible.sort(key=lambda p: (-p["liquidity_usd"], p["pair_address"]))
    selected = eligible[0]
    gaps = [k for k in ("dex_id", "price_usd") if selected[k] is None]
    for metric in ("volume_usd", "price_change_pct"):
        gaps.extend(f"{metric}.{w}" for w in WINDOWS if selected[metric][w] is None)
    return {
        "selection": "Highest reported positive USD liquidity among returned exact-base Solana pools.",
        "base_pool_count": len(pools),
        "eligible_pool_count": len(eligible),
        "selected_pool": selected,
        "alternate_pools": eligible[1:4],
        "observation_time_utc": None,
        "gaps": gaps,
    }


def parse_mint(payload, mint):
    reply = obj(payload)
    if "error" in reply:
        code = obj(reply["error"]).get("code")
        raise Unavailable(f"Solana RPC error {code}." if type(code) is int else "Solana RPC error.")
    result = obj(reply.get("result"))
    slot = obj(result.get("context")).get("slot")
    if (reply.get("jsonrpc") != "2.0" or reply.get("id") != 1 or "value" not in result
            or type(slot) is not int or slot < 0):
        raise Unavailable("Unsupported RPC response or missing slot.")
    if result["value"] is None:
        raise Unavailable("Account absent at finalized commitment.")
    account = obj(result["value"])
    owner = account.get("owner")
    if owner not in (TOKEN, TOKEN_2022) or account.get("executable") is not False:
        raise Unavailable("Account is not owned by a supported Solana token program.")
    data = obj(account.get("data"))
    parsed = obj(data.get("parsed"))
    info = obj(parsed.get("info"))
    program = "spl-token" if owner == TOKEN else "spl-token-2022"
    if data.get("program") != program or parsed.get("type") != "mint" or info.get("isInitialized") is not True:
        raise Unavailable("RPC did not return a parsed, initialized mint for this account.")
    gaps = []
    fields = {"program": program, "slot": slot, "commitment": "finalized", "gaps": gaps}
    for key, field in (("mintAuthority", "mint_authority"), ("freezeAuthority", "freeze_authority")):
        # Only a literal null is evidence of an unset authority.
        value = info.get(key, "unknown")
        if value is not None and not public_key(value):
            value = "unknown"
            gaps.append(field)
        fields[field] = value
    fields["extensions"] = []
    if owner == TOKEN_2022:
        extensions = info.get("extensions")
        if not isinstance(extensions, list):
            fields["extensions"] = None
            gaps.append("extensions")
        else:
            names = [identifier(obj(ext).get("extension")) for ext in extensions]
            fields["extensions"] = [name for name in names if name]
            if None in names or "unparseable" in names:
                gaps.append("extensions")
    return fields


def read_source(host, mint, parser):
    source = {"source": host, "status": "unavailable"}
    try:
        payload, age = fetch(host, mint)
        source["http_age_seconds"] = age
        source.update(parser(payload, mint))
        source["status"] = "partial" if source["gaps"] else "ok"
    except Unavailable as error:
        source["error"] = str(error)
    except (OSError, http.client.HTTPException):
        source["error"] = "Network, TLS or HTTP failure."
    except (ValueError, OverflowError, RecursionError):
        source["error"] = "Invalid or unsupported response data."
    source["checked_at_utc"] = timestamp()
    return source


def inspect_mint(mint):
    if not public_key(mint):
        return {"status": "invalid_input", "error": "Provide one exact 32-byte base58 Solana mint."}
    onchain = read_source(RPC, mint, parse_mint)
    market = read_source(DEX, mint, parse_market)
    statuses = {onchain["status"], market["status"]}
    status = statuses.pop() if len(statuses) == 1 else "partial"
    risks = []
    if public_key(onchain.get("mint_authority")):
        risks.append("Mint authority is set. Additional tokens may be minted.")
    if public_key(onchain.get("freeze_authority")):
        risks.append("Freeze authority is set. Token accounts may be frozen.")
    if onchain.get("extensions"):
        risks.append("Review Token-2022 extension settings before interpreting transfer behavior.")
    if onchain["status"] == "unavailable":
        risks.append("The account could not be verified as an initialized mint.")
    return {
        "status": status, "mint": mint, "checked_at_utc": timestamp(),
        "onchain": onchain, "market": market, "risks": risks,
        "unverified": [
            "Token authenticity and holder concentration",
            "Market observation time and freshness beyond HTTP headers",
            "Pool reserves, liquidity locks and reported trading activity",
            "Extension configuration, transfer restrictions, sellability and execution price",
        ],
    }


def main(args):
    report = inspect_mint(args[0] if len(args) == 1 else None)
    print(json.dumps(report, indent=2, allow_nan=False))
    return {"ok": 0, "invalid_input": 2}.get(report["status"], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
