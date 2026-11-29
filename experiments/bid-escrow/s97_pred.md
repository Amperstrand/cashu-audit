# Frozen predictions — §9.7 HTLC pool-sig refund PRE-expiry (the unmeasured cell)

*Written and committed BEFORE the first probe run (2026-11-29).
Pre-prediction research (spec + source reads, no mint behavior measured):
NUT-14 14.md refund-path text, banked spike-1 C-matrix + H-series
(research/NUT14-REFUND-VECTORS-RESULTS.md), and source inspection of
the two Nutshell arms' `/app/cashu/mint/conditions.py` (0.20.3, 0.21.0)
plus cdk's HTLC verify flow (mermaid in cdk docs, matching the
0.18.x pre-d6-fix behavior: preimage-field witness parses, missing
field falls through to P2PKWitness). Named slips: none — the brief's
prior ("unmeasured cell") stands; no measurement has run yet.*

Lock under test (conference-demo §9.7 shape): HTLC secret,
`data` = SHA256(preimage), tags `n_sigs=1`, `pubkeys=[buyer, runner,
arbiter]` (3-key pool), `refund=[buyer]`, `locktime`. Question: can
buyer+arbiter (2 pool sigs, NO preimage, NO refund key) spend BEFORE
locktime? If yes anywhere → PRE-EXPIRY-REFUND-POSSIBLE; if no
everywhere → MARGIN-MANDATORY (§2.3 locktime margin is a hard rule).

Arms: ns-0.20.3, ns-0.21.0, cdk-0.18.1, cdk-0.18.2 (standard
conformance-v2 recipe, `tools/nut_support.py --host-network`).

## Predictions

| cell | construction | ns-0.20.3 | ns-0.21.0 | cdk-0.18.1 | cdk-0.18.2 |
|---|---|---|---|---|---|
| S97-A | locktime now+3600, witness `{"signatures":[s_buy,s_arb]}` (natural, no preimage field) | **REJ** `11000 "HTLC requires preimage for main path."` | **REJ** `11000 "no HTLC preimage provided"` | **REJ** `50000 "Secret is not a HTLC secret"` | same as 0.18.1 |
| S97-B | same lock, witness `{"preimage":"","signatures":[s_buy,s_arb]}` (C8/H6 shape, FUTURE locktime) | **REJ** `11000 "HTLC requires preimage for main path."` ("" is falsy on 0.20.3) | **REJ** `11000 "HTLC preimage does not match."` ("" parses, hash mismatch; refund path not yet constructed) | **REJ** `50000 "Preimage does not match"` (locktime unexpired → preimage branch) | same |
| S97-C | control: locktime now−1000, `{"preimage":"","signatures":[s_buy]}` (C8/H6 refund shape) | **ACC** | **ACC** | **ACC** (refund branch, sig vs refund keys — pool+refund combined lock unmeasured on cdk, predicted to hold) | same |
| S97-D | control: FUTURE lock, preimage + 1 pool sig (runner) — C4 settle shape | **ACC** (locktime never gates the primary path) | **ACC** | **ACC** | same |

Mechanism (why A/B must fail everywhere): on both ns arms the refund
`SpendPath`/branch is only *constructed* when `locktime < now`, and the
HTLC primary path demands a matching preimage before pool sigs are
even counted — 2 pool sigs cannot buy the preimage gate pre-expiry.
On cdk 0.18.x the unexpired locktime routes to the preimage-hash
branch (refund branch requires `now >= locktime`); the natural no-field
witness additionally dies in the d6 P2PKWitness fallthrough.

## Verdict prediction

**MARGIN-MANDATORY.** No arm lets 2 pool sigs spend a preimage-gated
HTLC lock pre-expiry; §2.3's locktime-margin rule stays a hard
requirement on the current released arm set. Error identities above
are the citable evidence (0.20.3 vs 0.21.0 differ on both cells —
"" vs missing-field discrimination — and cdk differs on both).

Surprise protocol: any ACC where REJ is predicted, or any identity
drift → re-measure once with fresh secrets/keys (N≥2 rule), then
believe the repeat, not the anomaly.
