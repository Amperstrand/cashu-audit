# FINDINGS — Spike 1: NUT-11 2-of-3 escrow + timelock refund + NUT-14 preimage release

*2026-11-29. Arms: 4 local docker mints via the standard conformance-v2
recipe (`tools/nut_support.py --host-network --keep-containers`, FakeWallet
bolt11/sat): Nutshell/0.20.3, Nutshell/0.21.0, cdk-mintd/0.18.1,
cdk-mintd/0.18.2. Driver: `experiments/bid-escrow/bid_escrow.py` (raw
protocol, controlled secrets, MGV helpers reused: curl-UA http with 429
backoff, `mint_proofs`, point ops, fee-aware swap). Raw JSONL:
`artifacts/bid-escrow-20261129-run{3,4}.jsonl` (final probe, two
independent full passes — every cell measured N=2, verdicts identical,
zero drift). No real-Lightning funding (NUT-11/14 are token-level).*

## Verdicts

| leg | verdict | note |
|---|---|---|
| escrow-2of3 | **VALIDATED** | all key-combo cells match spec on all 4 arms |
| timelock (buyer single-key reclaim) | **VALIDATED** | blocked pre-expiry, reclaimable post-expiry on all 4 arms |
| nut14-preimage (oracle reveals preimage to settle) | **VALIDATED** | preimage is a hard gate on all 4 arms; one banked cdk caveat on the HTLC *refund fallback* witness shape (below), not the preimage leg |

## Process notes (spike discipline)

- PREDICTIONS.md was written and committed (`ade532a`) BEFORE the first
  arm boot / probe run. No prediction-order slip.
- **Probe bug 1 (run 1, archived as `…-run1-sharedsecret-probebug.jsonl`):**
  the first driver version reused ONE secret string across cells of the
  same lock shape — C is deterministic in the secret, so later cells
  re-minted the *same token* and died with `11001 "Token Already Spent"`
  (cdk checks P2PK conditions before the spent-check, so only
  valid-witness cells surfaced it — E2/E3/E6/R3, plus C8 on ns because C7
  had already spent the token there but not on cdk, where C7 fails). A
  surprising FAIL was treated as a probe bug until proven otherwise; fixed
  (fresh nonce per cell), full re-measure.
- **Probe bug 2 (run 2, archived as `…-run2-e5b-deterministic-sig.jsonl`):**
  `sign_schnorr(msg, None)` is DETERMINISTIC — the "two distinct sigs from
  one key" cell silently sent identical bytes (≡ the same-sig cell).
  Verified, then fixed with aux-rand and an `assert sa != sb` guard. All
  prior banked runs of this shape (conformance
  `p2pk_duplicate_signatures_fail`, MGV d7) also reused one sig hex — the
  distinct-sig shape was genuinely unmeasured until run 3.
- No prediction mismatch survived re-measurement in runs 3 and 4.

## Measured matrix (runs 3+4, both identical)

Legend: ACC = 2xx, REJ = 4xx. Predictions in `PREDICTIONS.md`.

| cell | construction | ns-0.20.3 | ns-0.21.0 | cdk-0.18.1 | cdk-0.18.2 | pred |
|---|---|---|---|---|---|---|
| SANITY | plain secret, no witness | ACC | ACC | ACC | ACC | ACC |
| E1 | 2-of-3: buyer+supplier | ACC | ACC | ACC | ACC | ACC |
| E2 | 2-of-3: buyer+arb | ACC | ACC | ACC | ACC | ACC |
| E3 | 2-of-3: supplier+arb | ACC | ACC | ACC | ACC | ACC |
| E4 | 1 sig (buyer only) | REJ | REJ | REJ | REJ | REJ |
| E5a | identical sig hex twice, one key | REJ | REJ | REJ | REJ | REJ |
| E5b | two DISTINCT sigs, one key | REJ | REJ | REJ | REJ | REJ |
| E6 | 3-of-3 | ACC | ACC | ACC | ACC | ACC |
| E7 | sig by non-pool key | REJ | REJ | REJ | REJ | REJ |
| R1 | escrow+locktime FUTURE, refund sig only | REJ | REJ | REJ | REJ | REJ |
| R2 | escrow+locktime PAST, buyer refund sig single-key | ACC | ACC | ACC | ACC | ACC |
| R3 | escrow+locktime PAST, 2-of-3 pool sigs | ACC | ACC | ACC | ACC | ACC |
| R4 | escrow+locktime PAST, 1-of-pool sig | REJ | REJ | REJ | REJ | REJ |
| C1 | HTLC no tags, valid preimage | ACC | ACC | ACC | ACC | ACC |
| C2 | wrong preimage | REJ | REJ | REJ | REJ | REJ |
| C3 | no witness | REJ | REJ | REJ | REJ | REJ |
| C4 | oracle-settle: pubkeys=[sup,arb] n_sigs=1, preimage+sup sig | ACC | ACC | ACC | ACC | ACC |
| C5 | same lock, sigs only (no preimage) | REJ | REJ | REJ | REJ | REJ |
| C6 | same lock, preimage only (no sigs) | REJ | REJ | REJ | REJ | REJ |
| C7 | HTLC+locktime PAST+refund=[buyer], natural `{"signatures":[…]}` | ACC | ACC | REJ | REJ | SPLIT |
| C8 | C7 with H6 shape `{"preimage":"","signatures":[…]}` | ACC | ACC | ACC | ACC | ACC |
| C9 | oracle-settle lock, wrong preimage + valid sig | REJ | REJ | REJ | REJ | REJ |

## Error identities (verbatim, run 3; cdk 0.18.1 ≡ 0.18.2)

Escrow lock: `data`=buyer, `pubkeys`=[supplier, arb], `n_sigs`="2",
`refund`=[buyer] (the 11.md:233 complex-example shape / Mostro pattern).

| cell | Nutshell/0.20.3 | Nutshell/0.21.0 | cdk-mintd/0.18.1/0.18.2 |
|---|---|---|---|
| E4 / R1 | `400 {"detail":"not enough pubkeys (3) or signatures (1) present for n_sigs (2).","code":11000}` | same | `400 {"code":20008,"detail":"P2PK spend conditions are not met"}` |
| E5a | `400 {"detail":"signatures must be unique.","code":11000}` | `400 {"detail":"signature threshold not met. 1 < 2.","code":11000}` | 20008 (above) |
| E5b | `400 {"detail":"signature threshold not met. 1 < 2.","code":11000}` | same | 20008 (above) |
| R4 | `400 {"detail":"signature threshold not met. 0 < 1.","code":11000}` | same | 20008 (above) |
| C2/C9 | `400 {"detail":"HTLC preimage does not match.","code":11000}` | same | `400 {"code":50000,"detail":"Preimage does not match"}` |
| C3 | `400 {"detail":"Witness is missing for htlc preimage","code":0}` | `400 {"detail":"no HTLC preimage provided","code":11000}` | `400 {"code":50000,"detail":"Secret is not a HTLC secret"}` |
| C5 | `400 {"detail":"no HTLC preimage provided","code":11000}` | same | `400 {"code":50000,"detail":"Secret is not a HTLC secret"}` |
| C6 | `400 {"detail":"no signatures in proof.","code":11000}` | same | `400 {"code":50000,"detail":"Witness did not provide signatures"}` |
| C7 | `200` (spent) | `200` (spent) | `400 {"code":50000,"detail":"Secret is not a HTLC secret"}` |

## Headline cells

1. **2-of-3 integrity holds on all 4 arms, including the previously
   unmeasured shape (E5b).** Two *distinct* signatures from ONE key do NOT
   satisfy `n_sigs=2` anywhere: every arm counts unique public keys
   (11.md:211), not raw signatures. Error identities prove the semantics —
   ns-0.20.3 answers E5a with hex-dedup ("signatures must be unique.") but
   E5b with key-counting ("signature threshold not met. 1 < 2."), i.e. the
   distinct-sig path is separately enforced; cdk rejects both with 20008.
   A single escrow participant cannot self-satisfy the 2-of-3 quorum on
   any audited arm.
2. **Timelock refund is a clean buyer fallback everywhere.** Pre-expiry
   single-key refund is refused (R1); post-expiry the buyer reclaims
   single-key (R2) AND the 2-of-3 pool pathway persists (R3, 11.md:217),
   while a below-threshold pool spend is still refused (R4). Matches F9
   ("healthy everywhere") on the current conformance-v2 arm set.
3. **NUT-14 preimage is a hard gate everywhere.** Preimage alone spends
   only when no `pubkeys` tag exists (C1); with claim keys, BOTH preimage
   and signatures are required (C4 vs C5/C6, 14.md:58-63); a wrong
   preimage is refused even with valid sigs (C2/C9). The oracle-reveals-
   preimage-to-settle pattern works verbatim on all 4 arms.
4. **C7 is the banked d6/F6 divergence, re-confirmed with no drift (not a
   new finding — registry row cdk#2252 item 6).** cdk 0.18.1/0.18.2 reject
   the natural HTLC refund witness `{"signatures":[…]}` with
   `50000 "Secret is not a HTLC secret"` (HTLCWitness.preimage is a
   required String; the P2PK-shaped witness falls through the untagged
   enum). Registry status: fixed on cdk main `cd8c84d9` (2026-10-03,
   unreleased, NOT in 0.18.3) — consistent with these released arms still
   rejecting. The H6 workaround shape (C8) is accepted by all 4 arms, so
   the escrow design's HTLC refund fallback is deployable today IF the
   spender emits `{"preimage":"","signatures":[…]}`.
5. Error-identity texture worth keeping: ns-0.20.3's C3 no-witness reply
   leaks `"code":0` ("Witness is missing for htlc preimage") — the
   pre-#1008 code-0 class from the census; 0.21.0 normalizes it to 11000.

## Divergences vs census/spec

None NEW. Every measured cell matches the frozen predictions and the
banked census/spec behavior; the only spec-divergent cell (C7 on cdk
0.18.1/0.18.2) is the already-registered, upstream-fixed-but-unreleased
d6 — re-confirmed verbatim, no drift, no registry change. No
`divergences/` doc warranted.

## Bidbook implications (money leg)

- The consumer-bid escrow leg is implementable on all 4 standard arms as
  designed: 2-of-3 (buyer, supplier, arbitrator) + locktime + buyer refund,
  and NUT-14 preimage-release settlement, with SIG_INPUTS witnesses.
- One deployment constraint: on cdk releases ≤0.18.3, any HTLC refund
  fallback spend MUST use the empty-preimage witness shape (C8), since
  wallet-natural shapes (omitted or null preimage) are refused. Nutshell
  arms accept both shapes.
- SIG_ALL variants are out of spike scope (see v2-baseline for their
  per-arm state; ns-0.20.3 has EXPECTED_FAIL rows on several
  `htlc_sigall_*` cells).

## Reproduce

```bash
/usr/bin/python3 tools/nut_support.py --host-network --keep-containers
/usr/bin/python3 experiments/bid-escrow/bid_escrow.py \
  ns-0.20.3=<url> ns-0.21.0=<url> cdk-0.18.1=<url> cdk-0.18.2=<url> \
  --jsonl out.jsonl        # URLs from research/mint-nut-support.json
```
