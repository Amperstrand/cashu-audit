# PREDICTIONS — bid-escrow spike (FROZEN before first probe run)

*2026-11-29. Written BEFORE any arm boot or probe run for this spike, per
audit-repo discipline. Predictions are grounded in banked evidence:
`research/CENSUS-nut10-11-14-correct-behaviour.md`,
`research/NUT14-REFUND-VECTORS-RESULTS.md` (F6/F7/F9),
`conformance/v2-baseline/{nutshell-0.20.3,nutshell-0.21.0,cdk-0.18.1,cdk-0.18.2}.json`
(weekly lane, same 4 arms), MGV artifacts
`experiments/must-gap-vectors/artifacts/mgv-02100-final.jsonl`, and spec
text `/root/src/NUTs/11.md`, `/root/src/NUTs/14.md`. Do not edit after
first run; mismatches are recorded in FINDINGS.md.*

Arms: ns-0.20.3, ns-0.21.0, cdk-0.18.1, cdk-0.18.2 (docker, host-network,
fakewallet, fresh random ports). All predictions use SIG_INPUTS (default
sigflag; no `sigflag` tag) — SIG_ALL is out of spike scope.

Key layout (Mostro-pattern escrow): `data` = buyer key; `pubkeys` =
[supplier, arbitrator]; pool = 3 keys; `n_sigs` = "2"; refund key = buyer
(single-key reclaim). HTLC legs: `data` = SHA256(preimage); oracle-settle
puts the claim keys in `pubkeys` and requires the preimage.

## Leg A — 2-of-3 escrow (P2PK, n_sigs=2, pool {buyer, supplier, arb})

| cell | construction | prediction (all 4 arms) | basis |
|---|---|---|---|
| SANITY | plain secret, no witness | ACCEPT | probe precondition (MGV SANITY ×9 mints) |
| E1 | sigs buyer+supplier | ACCEPT | v2-baseline p2pk_multisig_2of3 PASS ×4 |
| E2 | sigs buyer+arb | ACCEPT | same machinery, key-subset symmetric |
| E3 | sigs supplier+arb | ACCEPT | same (data key not privileged in Locktime MultiSig, 11.md:201) |
| E4 | sig buyer only (1 < 2) | REJECT | v2-baseline p2pk_partial_signatures_fail PASS ×4 |
| E5a | same sig hex twice (1 key, n_sigs=2) | REJECT | v2-baseline p2pk_duplicate_signatures_fail PASS ×4 |
| E5b | two DISTINCT sigs from one key (n_sigs=2) | REJECT | 11.md:211 unique-key counting; census d7 "both reject"; NOT covered verbatim by baseline (baseline reuses one sig hex) — flagged uncertain, esp. ns-0.20.3 (V6 duplicate-key leniency window) |
| E6 | sigs all 3 keys | ACCEPT | 11.md:205 (>= n_sigs) |
| E7 | sig by key NOT in pool | REJECT | sig verification must fail (CTRL-class negative, MGV) |

Error-identity prediction: nutshell "signature threshold not met" code
11000 (per MGV P2 body); cdk 400 with its own wording (code 11000-class).

## Leg B — timelock refund (P2PK, escrow secret + locktime + refund=[buyer])

Escrow secret = Leg A lock PLUS `["locktime", t]` and `["refund", buyer]`
(the 11.md:233 complex example shape).

| cell | construction | prediction | basis |
|---|---|---|---|
| R1 | locktime FUTURE, refund sig only (buyer) | REJECT ×4 | v2-baseline p2pk_locktime_before_expiry_refund_blocked PASS ×4; MGV P2 |
| R2 | locktime PAST, refund sig only (buyer single-key) | ACCEPT ×4 | v2-baseline p2pk_locktime_after_expiry_refund_succeeds PASS ×4; MGV P1/P2/F9 "healthy everywhere" |
| R3 | locktime PAST, 2-of-3 pool sigs, no refund sig | ACCEPT ×4 | 11.md:217 locktime-multisig continues after expiry; v2-baseline p2pk_locktime_after_expiry_primary_still_works PASS ×4 |
| R4 | locktime PAST, 1-of-pool sig (below n_sigs) | REJECT ×4 | threshold rule persists after expiry (same basis as E4) |

## Leg C — NUT-14 preimage release (HTLC)

| cell | construction | prediction | basis |
|---|---|---|---|
| C1 | HTLC no tags, valid preimage only | ACCEPT ×4 | MGV H1 ×9; v2-baseline htlc_preimage_only_no_pubkeys_succeeds PASS ×4 |
| C2 | wrong preimage | REJECT ×4 | v2-baseline htlc_wrong_preimage_fails PASS ×4 |
| C3 | no witness at all | REJECT ×4 | MGV H5 (ns-0.20.3 error body differs from ns-0.21.0 — record verbatim) |
| C4 | oracle-settle: pubkeys=[supplier,arb] n_sigs=1, witness = preimage + supplier sig | ACCEPT ×4 | v2-baseline htlc_multisig_2of3 + htlc_swap_preimage_and_signature_succeeds PASS ×4 |
| C5 | same lock, sigs only (no preimage field) | REJECT ×4 | v2-baseline htlc_signature_only_fails PASS ×4; cdk expected error code 50000 "Secret is not a HTLC secret" (witness parses as P2PKWitness, F6 mechanics) |
| C6 | same lock, preimage only, no sigs (0 < n_sigs=1) | REJECT ×4 | 14.md:58 receiver pathway requires BOTH; v2-baseline analog PASS ×4 |
| C7 | HTLC + locktime PAST + refund=[buyer], natural refund witness `{"signatures":[...]}` | ns-0.20.3 ACCEPT, ns-0.21.0 ACCEPT, cdk-0.18.1 REJECT, cdk-0.18.2 REJECT | BANKED divergence F6/d6: cdk HTLCWitness.preimage is required String; v2-baseline htlc_locktime_after_expiry_refund_succeeds FAIL on both cdk arms; MGV H3 ACCEPT on ns ≥0.19 |
| C8 | C7 with H6 workaround shape `{"preimage":"","signatures":[...]}` | ACCEPT ×4 | MGV H6 accepted everywhere incl. 0.21.0 artifact |
| C9 | oracle-settle lock, WRONG preimage + valid supplier sig | REJECT ×4 | hash equality must gate (14.md:90); MGV-class negative |

## Verdict thresholds (pre-registered)

- escrow-2of3 = VALIDATED iff E1-E3, E6 ACCEPT and E4, E5a, E5b, E7 REJECT
  on all 4 arms (E5b mismatch on one arm → PARTIAL + divergence doc).
- timelock = VALIDATED iff R1, R4 REJECT and R2, R3 ACCEPT on all 4 arms.
- nut14-preimage = VALIDATED iff C1, C4, C8 ACCEPT and C2, C3, C5, C6, C9
  REJECT on all 4 arms; C7 is the pre-known cdk d6 cell — cdk REJECT there
  does not invalidate the preimage leg (it is the refund-fallback caveat,
  already banked; record verbatim to confirm no drift).

Prediction-mismatch discipline: any surprising cell is a probe bug until
proven otherwise; surprising legs get repeated N>=2 with fresh proofs
before being recorded as properties.
