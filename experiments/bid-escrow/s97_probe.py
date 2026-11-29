#!/usr/bin/env python3
"""§9.7 spike probe: HTLC pool-sig refund PRE-expiry (the unmeasured cell).

Lock under test (conference-demo §9.7 shape): HTLC secret, data = H(preimage),
tags n_sigs=1, pubkeys=[buyer, runner, arbiter] (3-key pool), refund=[buyer],
locktime. Question: can BUYER+ARBITER (2 pool sigs, NO preimage, NO refund
key) spend it BEFORE locktime?

  S97-A  locktime now+3600, witness {"signatures":[s_buy,s_arb]} (natural)
  S97-B  same lock, witness {"preimage":"","signatures":[s_buy,s_arb]} (C8/H6
         shape — the ONLY previously-unmeasured pre-expiry cell: banked H4
         used the natural shape, banked H6 was post-expiry)
  S97-C  control: locktime now-1000, {"preimage":"","signatures":[s_buy]}
         (the C8 refund shape; must ACC everywhere)
  S97-D  control: FUTURE lock, preimage + 1 pool sig (C4 settle shape; must
         ACC everywhere — locktime must not gate the settle path)

Reuses bid_escrow helpers (htlc/htlc_wit/sign, cell conventions) and the MGV
stack (curl-UA http, mint_proofs, fee-aware try_swap). Fresh secret (nonce)
per cell. Predictions frozen in s97_pred.md BEFORE the first run; a surprising
verdict is auto re-measured once with fresh secrets/keys (N>=2 rule).

Usage:
  /usr/bin/python3 s97_probe.py NAME=URL [NAME=URL ...] [--jsonl PATH]

Exit 0 if cells RAN (verdicts are data). SKIP on SANITY failure = probe bug
or broken arm, not a finding.
"""
from __future__ import annotations

import json
import secrets
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "must-gap-vectors"))

from coincurve import PrivateKey  # noqa: E402

from must_gap_vectors import (  # noqa: E402
    crypto_selftest,
    http,
    keyset_id_ref,
    mint_proofs,
    try_swap,
    sign,
)
from bid_escrow import htlc, htlc_wit, verdict  # noqa: E402

PRED = {
    "S97-A": "REJECT", "S97-B": "REJECT",
    "S97-C": "ACCEPT", "S97-D": "ACCEPT",
}
ORDER = ["S97-A", "S97-B", "S97-C", "S97-D"]


def run_arm(base: str) -> dict:
    res: dict = {"base": base}
    st, body = http("GET", f"{base}/v1/info")
    if st != 200:
        res["error"] = f"info {st}"
        return res
    res["version"] = json.loads(body).get("version", "?")
    st, body = http("GET", f"{base}/v1/keys")
    ks = next((k for k in json.loads(body).get("keysets", [])
               if k.get("unit") == "sat" and "2" in k.get("keys", {})
               and k.get("active", True)), None)
    if not ks:
        res["error"] = "no active sat keyset"
        return res
    keyset_id_ref[0] = ks["id"]

    # SANITY: plain secret swap — probe precondition (must ACC)
    proofs, err = mint_proofs(base, ks, {2: [secrets.token_hex(16)]})
    if err or not proofs:
        res["SANITY"] = {"status": -1, "body": f"probe bug: {err}",
                         "verdict": "SKIP", "predict": "ACCEPT"}
        return res
    res["SANITY"] = dict(try_swap(base, proofs, 2), predict="ACCEPT")
    res["SANITY"]["verdict"] = verdict(res["SANITY"]["status"])

    # §9.7 key layout: pool [buyer, runner, arbiter], n_sigs=1,
    # refund=[buyer], preimage known only to the probe (oracle-side).
    sk_buy, sk_run, sk_arb = (PrivateKey() for _ in range(3))
    pk = lambda sk: sk.public_key.format().hex()
    preimage = secrets.token_bytes(32).hex()
    h = __import__("must_gap_vectors").sha256(bytes.fromhex(preimage)).hex()

    t_future = int(time.time()) + 3600   # FUTURE: refund path must be closed
    t_past = int(time.time()) - 1000     # PAST: refund path open (control C)

    def lock(t: int) -> str:
        return htlc(h, [("n_sigs", "1"),
                        ("pubkeys", [pk(sk_buy), pk(sk_run), pk(sk_arb)]),
                        ("refund", [pk(sk_buy)]),
                        ("locktime", str(t))])

    def cell(name: str, lock_fn, wit_fn) -> None:
        if name in res:
            return
        s = lock_fn()                      # fresh nonce => fresh token
        proofs, err = mint_proofs(base, ks, {2: [s]})
        if err or not proofs:
            res[name] = {"status": -1, "body": f"probe bug: {err}",
                         "verdict": "SKIP", "predict": PRED[name]}
            return
        proofs[0]["witness"] = wit_fn(s)
        res[name] = dict(try_swap(base, proofs, 2), predict=PRED[name])
        res[name]["verdict"] = verdict(res[name]["status"])

    # A/B: BUYER+ARBITER (2 pool sigs, no preimage, no refund key), FUTURE
    pool2 = lambda s: [sign(sk_buy, s), sign(sk_arb, s)]
    cell("S97-A", lambda: lock(t_future),
         lambda s: htlc_wit(None, pool2(s)))
    cell("S97-B", lambda: lock(t_future),
         lambda s: htlc_wit("", pool2(s)))
    # C: post-expiry buyer single-sig refund (C8/H6 shape) — sanity control
    cell("S97-C", lambda: lock(t_past),
         lambda s: htlc_wit("", [sign(sk_buy, s)]))
    # D: preimage + 1 pool sig (runner settles), FUTURE — sanity control
    cell("S97-D", lambda: lock(t_future),
         lambda s: htlc_wit(preimage, [sign(sk_run, s)]))
    return res


def mismatches(res: dict) -> list[str]:
    out = []
    for name in ORDER:
        c = res.get(name)
        if not c or c.get("verdict") == "SKIP":
            continue
        if c["verdict"] != c["predict"]:
            out.append(name)
    return out


def main() -> int:
    crypto_selftest()
    args = sys.argv[1:]
    jsonl = None
    if "--jsonl" in args:
        i = args.index("--jsonl")
        jsonl = args[i + 1]
        del args[i:i + 2]
    arms = [a.split("=", 1) for a in args if "=" in a]
    if not arms:
        print(__doc__)
        return 2

    all_res = []
    for name, url in arms:
        print(f"\n===== {name} @ {url}", flush=True)
        res = run_arm(url)
        surprising = mismatches(res)
        if surprising:
            print(f"  prediction mismatch: {surprising} -> re-measuring once",
                  flush=True)
            saved = {k: res.pop(k) for k in surprising}
            res2 = run_arm(url)
            for k in surprising:
                if k in res2 and res2[k].get("verdict") not in (None, "SKIP"):
                    res2[k]["rep"] = saved[k].get("verdict")
                    res[k] = res2[k]
            surprising = mismatches(res)
        all_res.append((name, res))
        for k in ["SANITY"] + ORDER:
            if k in res:
                c = res[k]
                extra = f" [first run: {c['rep']}]" if "rep" in c else ""
                print(f"  {k:7s} {c.get('verdict','?'):6s} "
                      f"(pred {c.get('predict','?'):6s}) "
                      f"{c.get('status')} {str(c.get('body',''))[:110]}"
                      f"{extra}", flush=True)
        if surprising:
            print(f"  STILL MISMATCHED after re-measure: {surprising}",
                  flush=True)

    print("\n==== MATRIX (accept=ACCEPT reject=REJECT skip=.) ====")
    hdr = "cell    " + "".join(f"{n:>11s}" for n, _ in all_res)
    print(hdr)
    for k in ORDER:
        row = f"{k:8s}"
        for _, res in all_res:
            c = res.get(k)
            v = "." if not c else c.get("verdict", "?")
            row += f"{v[:11]:>11s}"
        print(row)

    if jsonl:
        with open(jsonl, "a") as f:
            for name, res in all_res:
                f.write(json.dumps({"arm": name, **res}) + "\n")
        print(f"\njsonl -> {jsonl}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
