#!/usr/bin/env python3
"""bid-escrow spike probe: NUT-11 2-of-3 escrow + timelock refund + NUT-14
preimage release on local mint arms (raw protocol, controlled secrets).

The money leg of docs/06-BUILD-ON-MAP.md spike 1 (consumer-bid escrow):

  Leg A  2-of-3 escrow (Mostro pattern): data=buyer, pubkeys=[supplier,
         arbitrator], n_sigs=2 -> which key combos spend?
  Leg B  timelock refund: same escrow lock + locktime + refund=[buyer];
         buyer reclaims single-key after expiry.
  Leg C  NUT-14 preimage release: HTLC hash-lock; oracle-settle shape
         (pubkeys + n_sigs + preimage) and the HTLC refund fallback.

Helpers are reused from experiments/must-gap-vectors/must_gap_vectors.py
(crypto selftest, curl-UA http with 429 backoff, mint_proofs, point ops,
fee-aware try_swap). Predictions frozen in PREDICTIONS.md BEFORE any run.
Any cell whose verdict mismatches the frozen prediction is automatically
re-measured (fresh mint, fresh keys) once — surprising legs must repeat
before they are properties.

Usage:
  /usr/bin/python3 bid_escrow.py NAME=URL [NAME=URL ...] [--jsonl PATH]

Exit 0 if vectors RAN (verdicts are data). SKIP on SANITY failure = probe
bug or broken arm, not a finding.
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
    hash_to_curve,
    http,
    keyset_id_ref,
    mint_proofs,
    sha256,
    try_swap,
    witness,
    sign,
)

PRED = {
    # leg A
    "SANITY": "ACCEPT", "E1": "ACCEPT", "E2": "ACCEPT", "E3": "ACCEPT",
    "E4": "REJECT", "E5a": "REJECT", "E5b": "REJECT", "E6": "ACCEPT",
    "E7": "REJECT",
    # leg B
    "R1": "REJECT", "R2": "ACCEPT", "R3": "ACCEPT", "R4": "REJECT",
    # leg C
    "C1": "ACCEPT", "C2": "REJECT", "C3": "REJECT", "C4": "ACCEPT",
    "C5": "REJECT", "C6": "REJECT", "C7": "SPLIT", "C8": "ACCEPT",
    "C9": "REJECT",
}
ORDER = ["SANITY", "E1", "E2", "E3", "E4", "E5a", "E5b", "E6", "E7",
         "R1", "R2", "R3", "R4", "C1", "C2", "C3", "C4", "C5", "C6",
         "C7", "C8", "C9"]


def p2pk(data: str, tags: list) -> str:
    payload = {"nonce": secrets.token_hex(16), "data": data}
    if tags:
        payload["tags"] = [[k, *v] if isinstance(v, list) else [k, v]
                           for k, v in tags]
    return json.dumps(["P2PK", payload], separators=(",", ":"))


def htlc(data: str, tags: list) -> str:
    payload = {"nonce": secrets.token_hex(16), "data": data}
    if tags:
        payload["tags"] = [[k, *v] if isinstance(v, list) else [k, v]
                           for k, v in tags]
    return json.dumps(["HTLC", payload], separators=(",", ":"))


def htlc_wit(preimage: str | None, sigs: list[bytes] | None) -> str:
    d: dict = {}
    if preimage is not None:
        d["preimage"] = preimage
    if sigs is not None:
        d["signatures"] = [s.hex() for s in sigs]
    return json.dumps(d)


def verdict(status: int) -> str:
    return "ACCEPT" if 200 <= status < 300 else "REJECT"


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

    # SANITY: plain secret swap — probe precondition
    proofs, err = mint_proofs(base, ks, {2: [secrets.token_hex(16)]})
    if err or not proofs:
        res["SANITY"] = {"status": -1, "body": f"probe bug: {err}",
                         "verdict": "SKIP", "predict": "ACCEPT"}
        return res
    res["SANITY"] = dict(try_swap(base, proofs, 2), predict="ACCEPT")

    # escrow key layout
    sk_buy, sk_sup, sk_arb, sk_out = (PrivateKey() for _ in range(4))
    pk = lambda sk: sk.public_key.format().hex()

    def cell(name: str, secret: str, wit: str | None, amount: int = 2) -> None:
        if name in res:
            return
        proofs, err = mint_proofs(base, ks, {amount: [secret]})
        if err or not proofs:
            res[name] = {"status": -1, "body": f"probe bug: {err}",
                         "verdict": "SKIP", "predict": PRED[name]}
            return
        if wit is not None:
            proofs[0]["witness"] = wit
        res[name] = dict(try_swap(base, proofs, amount), predict=PRED[name])
        res[name]["verdict"] = verdict(res[name]["status"])

    t_past = int(time.time()) - 1000
    t_future = int(time.time()) + 3600

    # ---------- Leg A: 2-of-3 escrow (no locktime) ----------
    pool = [("n_sigs", "2"), ("pubkeys", [pk(sk_sup), pk(sk_arb)])]
    sA = p2pk(pk(sk_buy), pool)
    sg = lambda sk: [sign(sk, sA)]
    cell("E1", sA, witness(sg(sk_buy) + sg(sk_sup)))
    cell("E2", sA, witness(sg(sk_buy) + sg(sk_arb)))
    cell("E3", sA, witness(sg(sk_sup) + sg(sk_arb)))
    cell("E4", sA, witness(sg(sk_buy)))
    cell("E5a", sA, witness([sg(sk_buy)[0], sg(sk_buy)[0]]))  # same hex twice
    cell("E5b", sA, witness(sg(sk_buy) + sg(sk_buy)))  # distinct sigs, 1 key
    cell("E6", sA, witness(sg(sk_buy) + sg(sk_sup) + sg(sk_arb)))
    cell("E7", sA, witness(sg(sk_out)))

    # ---------- Leg B: escrow + locktime + refund=[buyer] ----------
    sB_f = p2pk(pk(sk_buy), pool + [("locktime", str(t_future)),
                                    ("refund", [pk(sk_buy)])])
    sB_p = p2pk(pk(sk_buy), pool + [("locktime", str(t_past)),
                                    ("refund", [pk(sk_buy)])])
    # R1: pre-expiry, refund sig only
    cell("R1", sB_f, witness([sign(sk_buy, sB_f)]))
    # R2: post-expiry, buyer refund sig single-key
    cell("R2", sB_p, witness([sign(sk_buy, sB_p)]))
    # R3: post-expiry, 2-of-3 pool sigs (primary pathway persists)
    cell("R3", sB_p, witness([sign(sk_buy, sB_p), sign(sk_sup, sB_p)]))
    # R4: post-expiry, 1-of-pool sig (below threshold)
    cell("R4", sB_p, witness([sign(sk_sup, sB_p)]))

    # ---------- Leg C: NUT-14 preimage release ----------
    preimage = secrets.token_bytes(32).hex()
    wrong_pre = secrets.token_bytes(32).hex()
    h = sha256(bytes.fromhex(preimage)).hex()
    # oracle-settle lock: claim keys supplier+arb, n_sigs=1, preimage required
    settle = [("n_sigs", "1"), ("pubkeys", [pk(sk_sup), pk(sk_arb)])]
    sC = htlc(h, settle)
    cell("C1", htlc(h, ""), htlc_wit(preimage, None))
    cell("C2", htlc(h, ""), htlc_wit(wrong_pre, None))
    cell("C3", htlc(h, ""), None)
    cell("C4", sC, htlc_wit(preimage, [sign(sk_sup, sC)]))
    cell("C5", sC, htlc_wit(None, [sign(sk_sup, sC)]))
    cell("C6", sC, htlc_wit(preimage, None))
    # HTLC refund fallback (banked d6 cell): locktime past + refund=[buyer]
    sC7 = htlc(h, [("locktime", str(t_past)), ("refund", [pk(sk_buy)])])
    cell("C7", sC7, witness([sign(sk_buy, sC7)]))  # natural wallet shape
    cell("C8", sC7, htlc_wit("", [sign(sk_buy, sC7)]))  # H6 workaround
    cell("C9", sC, htlc_wit(wrong_pre, [sign(sk_sup, sC)]))

    res["SANITY"]["verdict"] = verdict(res["SANITY"]["status"])
    return res


def mismatches(res: dict) -> list[str]:
    out = []
    for name in ORDER:
        c = res.get(name)
        if not c or c.get("verdict") == "SKIP":
            continue
        p = c.get("predict")
        if p == "SPLIT":
            continue
        if c["verdict"] != p:
            out.append(name)
    return out


def remeasure(base: str, res: dict, cells: list[str]) -> None:
    """Re-run surprising cells once with fresh secrets/keys (N>=2 rule)."""
    saved = {k: res.pop(k) for k in cells}
    res2 = run_arm(base)
    for k in cells:
        if k in res2 and res2[k].get("verdict") not in (None, "SKIP"):
            res[k] = res2[k]
            res[k]["rep"] = saved[k].get("verdict")  # first measurement
            res[k]["predict"] = saved[k].get("predict")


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
            remeasure(url, res, surprising)
            surprising = mismatches(res)
        all_res.append((name, res))
        for k in ORDER:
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

    print("\n==== MATRIX (accept=ACC reject=REJ skip=.) ====")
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
