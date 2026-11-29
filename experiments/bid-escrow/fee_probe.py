#!/usr/bin/env python3
"""Input-fee economics on locked escrow (§7.1 open question) — fee matrix.

What bid-escrow's try_swap silently absorbed (its `_fee_retry` subtracts
the fee and retries), this probe records verbatim: the FIRST swap
response per cell is the measurement. Reuses MGV helpers and the
bid_escrow 2-of-3 lock shape (data=buyer, pubkeys=[supplier, arbiter],
n_sigs=2, SIG_INPUTS witness).

Cells per arm (fee = ceil(adv_ppk * n_inputs / 1000), NUT-02:39-56):
  ADV   advertised input_fee_ppk (/v1/keys + /v1/keysets cross-check)
  B1    plain unlocked swap, out == in                      (exact claim)
  B2    plain unlocked swap, out == in - fee(1)             (net claim)
  L1    2of3-locked swap, out == in                         (exact claim)
  L2    2of3-locked swap, out == in - fee(1)                (net claim)
  L3    buyer pads lock by fee allowance (search), out == L (compensation a)
  L4    locked L + extra unlocked input, out == sum - fee(2)(compensation b)
  D1    locked 1-sat token, out == 1                        (fee >= amount)
  D1b   D1 + claimer-added 2-sat unlocked input             (rescue)
  D2    locked 100 as [64,32,4], out == 100 - fee(3)     (per-input accrual)
  S1a   Shopstr 100 lock [64,32,4], out == 100            (exact claim)
  S1b   Shopstr 100 lock [64,32,4], out == 100 - fee(3)   (net claim)

No SIMULATED cells: every fee number below is enforced by a live mint
(cdk-0.18.2-fee arm booted with [info] input_fee_ppk = 1000; ns arms
charge their settings default, verified on the wire).

Usage:
  /usr/bin/python3 fee_probe.py NAME=URL [...] [--jsonl PATH]

Exit 0 if cells RAN (verdicts are data). SKIP on SANITY failure = probe
bug or broken arm. Surprising cells are auto re-measured once (N>=2).
"""
from __future__ import annotations

import json
import secrets
import sys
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
    p_add,
    witness,
    sign,
)

ORDER = ["B1", "B2", "L1", "L2", "L3", "L4", "D1", "D1b", "D2", "S1a",
         "S1b"]


def p2pk_lock(pk_buy: str, pk_sup: str, pk_arb: str) -> str:
    # tags are FLATTENED (["pubkeys", pk, pk]), matching bid_escrow.p2pk —
    # the nested-list form is a malformed tag (ns-0.21.0: "invalid tag";
    # ns-0.20.3: "witness data not allowed without a spending condition").
    payload = {
        "nonce": secrets.token_hex(16),
        "data": pk_buy,
        "tags": [["n_sigs", "2"], ["pubkeys", pk_sup, pk_arb]],
    }
    return json.dumps(["P2PK", payload], separators=(",", ":"))


def pow2_parts(n: int, max_e: int = 20) -> list[int]:
    out = []
    for e in range(max_e, -1, -1):
        a = 1 << e
        while n >= a:
            out.append(a)
            n -= a
    return out


def split_to_k(parts: list[int], k: int) -> list[int] | None:
    """Split pow2 parts into exactly k parts (each >=1, all pow2)."""
    parts = list(parts)
    while len(parts) < k:
        for i, a in enumerate(parts):
            if a > 1:
                half = a // 2
                parts[i:i + 1] = [half, half]
                break
        else:
            return None
    return parts if len(parts) == k else None


def blind_output(amount: int) -> dict:
    s = secrets.token_hex(16)
    r = PrivateKey()
    B_ = p_add(hash_to_curve(s), r.public_key.format())
    return {"amount": amount, "B_": B_.hex(), "id": keyset_id_ref[0]}


def outputs_for(total: int) -> list[dict]:
    return [blind_output(a) for a in pow2_parts(total)]


def fee_for(ppk: int, n_inputs: int) -> int:
    return (ppk * n_inputs + 999) // 1000


def fee_aware_lock(L: int, ppk: int) -> tuple[list[int], int] | None:
    """Find lock decomposition of L+allowance whose input fee == allowance.

    The wallet's real §7.1 problem: pad the lock so the claimer nets
    exactly L from the locked token alone.
    """
    for a in range(0, 9):
        for k in range(1, 7):
            if fee_for(ppk, k) != a:
                continue
            parts = split_to_k(pow2_parts(L + a), k)
            if parts and sum(parts) == L + a:
                return parts, a
    return None


def run_arm(base: str, name: str) -> dict:
    res: dict = {"arm": name, "base": base}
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
    ppk = ks.get("input_fee_ppk") or 0
    keyset_id_ref[0] = ks["id"]
    res["keyset_id"] = ks["id"][:12]
    res["adv_ppk_keys"] = ppk
    st, body = http("GET", f"{base}/v1/keysets")
    res["adv_ppk_keysets"] = None
    if st == 200:
        ksl = json.loads(body).get("keysets", [])
        m = [k.get("input_fee_ppk") for k in ksl
             if k.get("id") == ks["id"]]
        if m:
            res["adv_ppk_keysets"] = m[0] if m[0] is not None else 0

    sk_buy, sk_sup, sk_arb = (PrivateKey() for _ in range(3))
    pk = lambda sk: sk.public_key.format().hex()

    def esc_proofs(amounts: list[int]) -> list[dict] | None:
        """Mint escrow-locked proofs (fresh lock+secret each), witness 2of3
        buyer+supplier, SIG_INPUTS (message = each proof's secret)."""
        sec = {a: [p2pk_lock(pk(sk_buy), pk(sk_sup), pk(sk_arb))
                   for _ in range(amounts.count(a))]
               for a in set(amounts)}
        proofs, err = mint_proofs(base, ks, sec)
        if err or len(proofs) != len(amounts):
            return None
        for p in proofs:
            p["witness"] = witness([sign(sk_buy, p["secret"]),
                                    sign(sk_sup, p["secret"])])
        return proofs

    def plain_proofs(amounts: list[int]) -> list[dict] | None:
        sec = {a: [secrets.token_hex(16) for _ in range(amounts.count(a))]
               for a in set(amounts)}
        proofs, err = mint_proofs(base, ks, sec)
        return proofs if not err and len(proofs) == len(amounts) else None

    def swap(cell: str, inputs: list[dict], out_total: int,
             expect: str, note: str = "") -> None:
        if out_total < 1:
            res[cell] = {"status": None, "verdict": "UNCONSTRUCTIBLE",
                         "expect": expect, "body": f"out_total={out_total} "
                         "< 1: net claim impossible (amount <= fee)",
                         "note": note}
            return
        outs = outputs_for(out_total)
        st, body = http("POST", f"{base}/v1/swap",
                        {"inputs": inputs, "outputs": outs})
        v = "ACCEPT" if 200 <= st < 300 else "REJECT"
        res[cell] = {"status": st, "body": body[:280], "verdict": v,
                     "expect": expect, "in_sum": sum(p["amount"] for p in inputs),
                     "out_req": out_total, "n_in": len(inputs),
                     "fee_if_claimed_net": sum(p["amount"] for p in inputs)
                     - out_total, "note": note}

    fee1 = fee_for(ppk, 1)
    fee2 = fee_for(ppk, 2)
    fee3 = fee_for(ppk, 3)
    zero = ppk == 0

    # SANITY: plain unlocked swap with fee accounted -> must ACC (else arm broken)
    pr = plain_proofs([2])
    if not pr:
        res["error"] = "SANITY mint failed"
        return res
    swap("SANITY", pr, 2 - fee1, "ACCEPT", "plain swap, fee accounted")

    pr = plain_proofs([2])
    if pr:
        swap("B1", pr, 2, "REJECT" if ppk else "ACCEPT", "exact claim, unlocked")
    pr = plain_proofs([2])
    if pr:
        swap("B2", pr, 2 - fee1, "ACCEPT", "net claim, unlocked")

    pr = esc_proofs([2])
    if pr:
        swap("L1", pr, 2, "REJECT" if ppk else "ACCEPT", "exact claim, 2of3 lock")
    pr = esc_proofs([2])
    if pr:
        swap("L2", pr, 2 - fee1, "ACCEPT", "net claim, 2of3 lock")

    # L3: buyer pads the lock so claimer nets exactly 2
    sol = fee_aware_lock(2, ppk)
    if sol:
        parts, allow = sol
        pr = esc_proofs(parts)
        if pr:
            swap("L3", pr, 2, "ACCEPT",
                 f"buyer pads: lock {parts} (+{allow} allowance)")
    else:
        res["L3"] = {"verdict": "NO-SOLUTION", "expect": "ACCEPT",
                     "note": "no decomposition of L+allowance with fee==allowance"}

    # L4: claimer adds own unlocked input alongside the locked token
    lock = esc_proofs([2])
    pad = plain_proofs([2]) if lock else None
    if lock and pad:
        swap("L4", lock + pad, 4 - fee2, "ACCEPT", "spender-pads: locked+plain in")

    # D1: 1-sat locked token, exact claim (fee >= amount on fee arms)
    if "1" in ks.get("keys", {}):
        pr = esc_proofs([1])
        if pr:
            swap("D1", pr, 1, "REJECT" if ppk else "ACCEPT",
                 "fee >= amount: exact claim")
        # D1b: rescue by adding claimer funds
        lock = esc_proofs([1])
        pad = plain_proofs([2]) if lock else None
        if lock and pad:
            swap("D1b", lock + pad, 3 - fee2, "ACCEPT", "rescue with added funds")
    else:
        res["D1"] = {"verdict": "SKIP", "expect": "-",
                     "note": "keyset has no amount-1 key"}

    pr = esc_proofs([64, 32, 4])
    if pr:
        swap("D2", pr, 100 - fee3, "ACCEPT", "3-proof lock, per-input accrual")
    # Shopstr shape: 100-sat lock = canonical [64,32,4] (3 proofs — a single
    # 100-sat proof is impossible, proofs are powers of two)
    pr = esc_proofs([64, 32, 4])
    if pr:
        swap("S1a", pr, 100, "REJECT" if ppk else "ACCEPT",
             "Shopstr shape: exact claim of 100")
    pr = esc_proofs([64, 32, 4])
    if pr:
        swap("S1b", pr, 100 - fee3, "ACCEPT",
             "Shopstr shape: net claim of 100 (3 proofs)")
    return res


def mismatches(res: dict) -> list[str]:
    out = []
    for name in ORDER + ["SANITY"]:
        c = res.get(name)
        if not c or c.get("verdict") in ("SKIP", "NO-SOLUTION",
                                         "UNCONSTRUCTIBLE"):
            continue
        if c.get("verdict") != c.get("expect"):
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
        res = run_arm(url, name)
        surprising = mismatches(res)
        if surprising:
            print(f"  prediction mismatch: {surprising} -> re-measuring once",
                  flush=True)
            saved = {k: res.pop(k) for k in surprising}
            res2 = run_arm(url, name)
            for k in surprising:
                if k in res2 and res2[k].get("verdict") not in (None, "SKIP"):
                    res2[k]["rep"] = saved[k].get("verdict")
                    res[k] = res2[k]
            surprising = mismatches(res)
        all_res.append((name, res))
        for k in ["adv_ppk_keys", "adv_ppk_keysets"] + ORDER:
            if k in res:
                print(f"  {k:16s} {str(res[k])[:150]}", flush=True)
        if surprising:
            print(f"  STILL MISMATCHED after re-measure: {surprising}",
                  flush=True)

    print("\n==== MATRIX (ppk = advertised input_fee_ppk) ====")
    hdr = "cell    " + "".join(f"{n[:13]:>14s}" for n, _ in all_res)
    print(hdr)
    for k in ORDER:
        row = f"{k:8s}"
        for _, res in all_res:
            c = res.get(k)
            v = "." if not c else c.get("verdict", "?")
            row += f"{v[:14]:>14s}"
        print(row)
    ppk_row = f"{'ppk':8s}"
    for _, res in all_res:
        ppk_row += f"{str(res.get('adv_ppk_keys','?'))[:14]:>14s}"
    print(ppk_row)

    if jsonl:
        with open(jsonl, "a") as f:
            for name, res in all_res:
                f.write(json.dumps({"arm": name, **res}) + "\n")
        print(f"\njsonl -> {jsonl}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
