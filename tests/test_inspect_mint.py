"""Offline tests. Run from the repo with python -B -m unittest discover -s tests."""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import MagicMock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "wickline" / "scripts" / "inspect_mint.py"
SPEC = importlib.util.spec_from_file_location("inspect_mint", SCRIPT)
reader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reader)

MINT = "So11111111111111111111111111111111111111112"
QUOTE = "9pan9bMn5HatX4EJdBwg9VgCa7Uz5HL8N1m5D3NdXejP"
ADDRESS = "1" * 31 + "2"
OTHER = "1" * 31 + "3"


def pair(address=ADDRESS, usd=100):
    return {
        "chainId": "solana", "pairAddress": address, "dexId": "orca",
        "baseToken": {"address": MINT, "symbol": "untrusted metadata"},
        "quoteToken": {"address": QUOTE}, "url": "https://untrusted.invalid",
        "liquidity": {"usd": usd}, "priceUsd": "0.000000012345678901",
        "volume": {"m5": 0, "h1": 80, "h6": 200, "h24": 400},
        "priceChange": {"m5": -2, "h1": 0, "h6": 1.2, "h24": 10},
    }


def rpc(token_2022=False):
    info = {"isInitialized": True, "mintAuthority": None, "freezeAuthority": None}
    account = {
        "owner": reader.TOKEN_2022 if token_2022 else reader.TOKEN, "executable": False,
        "data": {
            "program": "spl-token-2022" if token_2022 else "spl-token",
            "parsed": {"type": "mint", "info": info},
        },
    }
    return {"jsonrpc": "2.0", "id": 1, "result": {"context": {"slot": 42}, "value": account}}


def run_cli(*args):
    with redirect_stdout(io.StringIO()) as output:
        code = reader.main(args)
    return code, json.loads(output.getvalue())


class MintTests(unittest.TestCase):
    def test_rejects_input_before_network(self):
        with patch.object(reader, "fetch") as fetch:
            for args in [(), ("SOL",), ("0" * 32,), ("1" * 31,), ("1" * 33,),
                         ("z" * 44,), (MINT + " ",), ("https://invalid.example",),
                         (MINT, "--url", "https://invalid.example")]:
                with self.subTest(args=args):
                    code, out = run_cli(*args)
                    self.assertEqual((code, out["status"]), (2, "invalid_input"))
                    self.assertNotIn("invalid.example", json.dumps(out))
            fetch.assert_not_called()
        self.assertTrue(reader.public_key("1" * 32))
        self.assertTrue(reader.public_key(MINT))
        self.assertTrue(reader.public_key(QUOTE))

    def test_pool_selection_excludes_wrong_base_and_chain_and_duplicates(self):
        opposite = dict(pair(OTHER, 5000), baseToken={"address": QUOTE}, quoteToken={"address": MINT})
        rows = [opposite, dict(pair(OTHER, 4000), chainId="ethereum"),
                pair(OTHER, 20), pair(), pair(), None]
        market = reader.parse_market(rows, MINT)
        self.assertEqual(market["base_pool_count"], 2)
        self.assertEqual(market["selected_pool"]["pair_address"], ADDRESS)
        self.assertEqual(market["alternate_pools"][0]["liquidity_usd"], 20)
        self.assertIsNone(market["observation_time_utc"])
        self.assertNotIn("untrusted", json.dumps(market))

    def test_gaps_preserve_zero_and_negative_changes(self):
        row = pair()
        del row["volume"]["h24"]
        row["volume"]["h1"] = -20
        row["priceChange"]["h6"] = False
        row["priceChange"]["h24"] = float("nan")
        row["priceUsd"] = "NaN"
        market = reader.parse_market([row], MINT)
        pool = market["selected_pool"]
        self.assertEqual(pool["volume_usd"]["m5"], 0)
        self.assertEqual(pool["price_change_pct"]["m5"], -2)
        self.assertEqual(pool["price_change_pct"]["h1"], 0)
        self.assertEqual(set(market["gaps"]), {"price_usd", "volume_usd.h24", "volume_usd.h1",
                                              "price_change_pct.h6", "price_change_pct.h24"})
        json.dumps(market, allow_nan=False)

    def test_no_pool_fallback_to_missing_liquidity_or_wrong_mint(self):
        for rows in [[], {}, [pair(usd=None)], [pair(usd=0)], [pair(usd=float("inf"))],
                     [pair(usd=True)], [pair(address="wrong")], [dict(pair(), baseToken=[])]]:
            with self.subTest(rows=rows), self.assertRaises(reader.Unavailable):
                reader.parse_market(rows, MINT)

    def test_missing_authority_is_distinct_from_null(self):
        fixture = rpc()
        del fixture["result"]["value"]["data"]["parsed"]["info"]["mintAuthority"]
        result = reader.parse_mint(fixture, MINT)
        self.assertEqual(result["mint_authority"], "unknown")
        self.assertEqual(result["gaps"], ["mint_authority"])
        self.assertIsNone(result["freeze_authority"])

    def test_rpc_rejects_absent_unparsed_or_non_mint_accounts(self):
        account = rpc()["result"]["value"]
        data = account["data"]
        for value in [None, {}, dict(account, owner=MINT), dict(account, executable=True),
                      dict(account, data=["encoded", "base64"]),
                      dict(account, data=dict(data, parsed={"type": "account"})),
                      dict(account, data=dict(data, program="spl-token-2022")),
                      dict(account, data=dict(data, parsed={"type": "mint", "info": {"isInitialized": False}}))]:
            fixture = rpc()
            fixture["result"]["value"] = value
            with self.subTest(value=value), self.assertRaises(reader.Unavailable):
                reader.parse_mint(fixture, MINT)

    def test_token_2022_only_reports_extension_names(self):
        fixture = rpc(True)
        info = fixture["result"]["value"]["data"]["parsed"]["info"]
        self.assertIn("extensions", reader.parse_mint(fixture, MINT)["gaps"])
        info.update(mintAuthority=ADDRESS, freezeAuthority=OTHER, extensions=[
            {"extension": "transferFeeConfig", "state": {"untrusted": "metadata"}},
            {"extension": "permanentDelegate"},
        ])
        with patch.object(reader, "fetch", side_effect=[(fixture, 1), ([pair()], 2)]):
            code, out = run_cli(MINT)
        self.assertEqual((code, out["status"]), (0, "ok"))
        self.assertEqual(out["onchain"]["extensions"], ["transferFeeConfig", "permanentDelegate"])
        self.assertEqual(out["onchain"]["mint_authority"], ADDRESS)
        self.assertEqual(out["onchain"]["freeze_authority"], OTHER)
        self.assertEqual(len(out["risks"]), 3)
        self.assertNotIn("untrusted", json.dumps(out))
        info["extensions"].append({"extension": "bad text"})
        self.assertIn("extensions", reader.parse_mint(fixture, MINT)["gaps"])

    def test_partial_data_and_errors_do_not_impersonate_success(self):
        error = {"error": {"code": -32005, "message": "untrusted text"}}
        for results, expected in [
            ([(rpc(), 1), TimeoutError()], "partial"),
            ([(error, 0), ([pair()], 1)], "partial"),
            ([(rpc(), 1), ([dict(pair(), volume={})], 1)], "partial"),
            ([(error, 0), ([], 0)], "unavailable"),
        ]:
            with self.subTest(expected=expected), patch.object(reader, "fetch", side_effect=results):
                code, out = run_cli(MINT)
            self.assertEqual((code, out["status"]), (1, expected))
            self.assertTrue(out["unverified"])
            self.assertNotIn("untrusted", json.dumps(out))

    def test_age_checks_ignore_pair_creation_time(self):
        now = datetime.now(timezone.utc)
        date = format_datetime(now, usegmt=True)
        for headers in [{}, {"Date": "invalid"}, {"Date": date, "Age": "60"},
                        {"Date": date, "Age": "30", "Cache-Control": "public, max-age=30"},
                        {"Date": format_datetime(now - timedelta(minutes=2), usegmt=True)},
                        {"Date": format_datetime(now + timedelta(minutes=2), usegmt=True)}]:
            with self.subTest(headers=headers), self.assertRaises(reader.Unavailable):
                reader.check_age(headers)
        self.assertEqual(reader.check_age({"Date": date, "Age": "5"}), 5)
        self.assertTrue(reader.parse_market([dict(pair(), pairCreatedAt=1)], MINT)["selected_pool"])

    @patch.object(reader.http.client, "HTTPSConnection")
    def test_fixed_transport_and_redirect_refusal(self, connection):
        conn = connection.return_value
        response = MagicMock()
        conn.getresponse.return_value.__enter__.return_value = response
        response.status = 200
        response.headers = {"Date": format_datetime(datetime.now(timezone.utc), usegmt=True)}
        response.read.side_effect = [json.dumps(rpc()).encode(), json.dumps([pair()]).encode()]
        code, report = run_cli(MINT)
        self.assertEqual((code, report["status"]), (0, "ok"))
        self.assertEqual([c.args[0] for c in connection.call_args_list],
                         ["api.mainnet.solana.com", "api.dexscreener.com"])
        rpc_call, dex_call = conn.request.call_args_list
        self.assertEqual(rpc_call.args[:2], ("POST", "/"))
        self.assertEqual(json.loads(rpc_call.args[2]), {
            "jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
            "params": [MINT, {"commitment": "finalized", "encoding": "jsonParsed"}],
        })
        self.assertEqual(dex_call.args[:3], ("GET", "/token-pairs/v1/solana/" + MINT, None))
        response.status = 302
        response.headers = {"Location": "https://untrusted.invalid"}
        code, report = run_cli(MINT)
        self.assertEqual((code, report["status"]), (1, "unavailable"))
        self.assertIn("302", report["market"]["error"])
        self.assertEqual(connection.call_count, 4)


if __name__ == "__main__":
    unittest.main()
