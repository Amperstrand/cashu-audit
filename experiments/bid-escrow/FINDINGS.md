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

---

# FINDINGS — Spike 2: input-fee economics on locked escrow (§7.1 open question)

*2026-11-29 (same day, second lane). Arms: the 4 standard arms above +
**cdk-0.18.2-fee** (same recipe, config TOML adds `[info] input_fee_ppk =
1000` — the knob EXISTS at 0.18.x, documented in v0.18.2
`example.config.toml`; NO SIMULATED cells, every fee number below is
enforced by a live mint). Driver: `experiments/bid-escrow/fee_probe.py`
(records the FIRST swap response verbatim — unlike `try_swap`, which
silently subtracts fees and retries). Raw JSONL:
`artifacts/fee-probe-20261129-run{2,3}.jsonl` (two independent full
passes, identical verdicts, zero drift, zero re-measures). Frozen
predictions: `fee_pred.md`, committed `105baf2` before the first probe
run. Predictions matched every cell of run 2 and run 3.*

## Verdict: **MIXED**

- Zero input fees are **NOT required for escrow correctness** — every
  compensation mode works on every arm (measured, see L3/L4/D1b). The
  constraint is a **deployment choice**, rational at small amounts.
- But one corner is **fundamental arithmetic**: a locked token whose
  amount ≤ the per-input fee is unspendable without external funds (D1),
  and any `ppk > 0` charges ≥ 1 sat per swap (NUT-02 ceil), i.e. ≥ 1% of
  a 100-sat escrow — exactly Shopstr's cap.

## Baseline (the measurement the bid-escrow spike never took)

| arm | advertised `input_fee_ppk` (`/v1/keys` ≡ `/v1/keysets`) |
|---|---|
| ns-0.20.3 | **100** (nutshell `MintSettings.mint_input_fee_ppk` default) |
| ns-0.21.0 | **100** |
| cdk-0.18.1 | 0 |
| cdk-0.18.2 | 0 |
| cdk-0.18.2-fee | 1000 (our knob) |

The ns arms charge input fees **by default**: 1 sat per 1–10 inputs.
bid-escrow's `try_swap` `_fee_retry` silently absorbed this — its
amount-2 ns cells actually minted 1-sat outputs after retry — so the
previous spike measured escrow *gating* on fee-paying swaps without ever
recording that the fee was being paid. A "zero-fee mint" (Shopstr's
requirement) on nutshell needs explicit operator action
(`MINT_INPUT_FEE_PPK=0`); cdk mints are zero-fee by default.

## Fee matrix (runs 2+3, identical; ACC/REJ = swap verdict)

| cell | construction | ns-0.20.3 | ns-0.21.0 | cdk-0.18.1 | cdk-0.18.2 | cdk-fee | pred |
|---|---|---|---|---|---|---|---|
| B1 | plain 2-sat swap, out=2 (exact) | REJ | REJ | ACC | ACC | REJ | REJ (fee arms) |
| B2 | plain swap, out=2−fee | ACC (net 1) | ACC (net 1) | ACC | ACC | ACC (net 1) | ACC |
| L1 | **2-of-3 locked** swap, out=2 (exact) | REJ | REJ | ACC | ACC | REJ | REJ (fee arms) |
| L2 | locked swap, out=2−fee | ACC (net 1) | ACC (net 1) | ACC | ACC | ACC (net 1) | ACC |
| L3 | buyer pads lock (search), out=2 | ACC | ACC | ACC | ACC | ACC | ACC |
| L4 | locked 2 + plain 2 inputs, out=4−fee | ACC | ACC | ACC | ACC | ACC | ACC |
| D1 | locked **1-sat** token, out=1 | REJ | REJ | ACC | ACC | REJ | REJ (fee arms) |
| D1b | D1 + claimer's 2-sat input | ACC | ACC | ACC | ACC | ACC | ACC |
| D2 | locked 100 = [64,32,4], out=100−fee(3) | ACC (net 99) | ACC (net 99) | ACC | ACC | ACC (net 97) | ACC |
| S1a | Shopstr 100 lock, out=100 (exact) | REJ | REJ | ACC | ACC | REJ | REJ (fee arms) |
| S1b | Shopstr 100 lock, net claim | ACC (99) | ACC (99) | ACC | ACC | ACC (97) | ACC |

L3 padding solutions found by the probe's `fee_aware_lock` search:
ns (ppk 100) lock = `[2,1]` (3 sats, 2 inputs, allowance 1); cdk-fee
(ppk 1000) lock = `[2,2]` (4 sats, 2 inputs, allowance 2); zero-fee
arms = `[2]`. Shopstr-shape padding on cdk-fee would be `[64,32,4,4]`
(104 sats, 4 inputs, allowance 4 → claimer nets 100).

## Verbatim error identities (fee-flavored 400s; ns 0.20.3 ≡ 0.21.0)

| cell | Nutshell/0.20.3 & 0.21.0 | cdk-0.18.2-fee |
|---|---|---|
| B1/L1 (exact claim, 2-sat) | `{"detail":"inputs (2) - fees (1) vs outputs (2) are not balanced.","code":11000}` | `{"code":11005,"detail":"Inputs: 2, Outputs: 2, expected_fee: 1. Transaction inputs should equal outputs less fee"}` |
| D1 (1-sat locked) | `{"detail":"inputs (1) - fees (1) vs outputs (1) are not balanced.","code":11000}` | `{"code":11005,"detail":"Inputs: 1, Outputs: 1, expected_fee: 1. Transaction inputs should equal outputs less fee"}` |
| S1a (100-sat lock) | `{"detail":"inputs (100) - fees (3) vs outputs (100) are not balanced.","code":11000}` (ns fee=1) | `{"code":11005,"detail":"Inputs: 100, Outputs: 100, expected_fee: 3. ..."}` |

- **L1's error is the fee error, not a witness error** — with a valid
  2-of-3 witness attached, the locked input is fee-accounted exactly
  like an unlocked one on both families. Fee semantics and NUT-11
  gating are orthogonal layers that compose cleanly.
- cdk's identity helpfully states `expected_fee` (and accepts any
  correctly-fee-balanced swap); ns's states the failed equation. Both
  implement NUT-02:43 (`sum(inputs) - fees == sum(outputs`) — no
  divergence found, only wording.

## Answers to the three §7.1 questions

1. **Can the locked token be spent at all when the fee exceeds available
   outputs?** No — D1: the 1-sat 2-of-3-locked token with fee 1 is
   refused on every fee arm (identities above), and a "net" claim is
   unconstructible (output would be 0; amounts are positive powers of
   two). It is recoverable only by adding the claimer's own inputs
   (D1b, ACC everywhere) — the token itself can never fund its own fee.
2. **When it can be spent, who eats the fee?** **The recipient, by
   default** — the fee comes out of the locked amount itself (L2: lock
   2, valid 2-of-3 witness, claimer nets 1). No protocol mode spends the
   locked amount whole. The spender-eats-fee mode (L4: claimer adds
   unlocked inputs) and the buyer-pads mode (L3: allowance added at lock
   time from the *advertised* ppk) both work on all 5 arms.
3. **Does the fee break the escrow contract?** Yes, uncompensated: buyer
   locks 100 → supplier nets 99 (ns, ppk 100) or 97 (cdk-fee, ppk 1000,
   3-proof lock at 1 sat/input). All spec-side compensations measured
   working: buyer fee-allowance padding (needs the decomposition search
   — proof amounts are powers of two, and more proofs mean more fee),
   claimer-added fee inputs, and a **fee-aware pre-swap is NOT viable
   for the locked token** (a coordinator cannot pre-swap a token only
   the witness holders can spend — that mode drops out; the coordinator
   can only pre-swap *its own* unlocked float).

## Recommendation for bidbook docs/08 §7.1

- The zero-input-fee allowlist is **not a correctness requirement** —
  it is an economics choice. If kept, note that on nutshell it demands
  explicit operator config (`MINT_INPUT_FEE_PPK=0`, default is 100).
- If fee-charging mints are allowed: (a) buyer pads the lock by
  `ceil(ppk × k / 1000)` where k = the proof count of the padded lock
  (requires the decomposition search above — feasible, measured); (b)
  enforce a floor of `amount ≥ 1 + per-input fee` per locked proof (the
  D1 dust corner is unsatisfiable otherwise); (c) expect ≥ 1 sat per
  swap floor at ANY ppk>0 — at the 100-sat cap that is ≥ 1% (3% for the
  canonical 3-proof lock at 1 sat/input), which is the actual reason
  Shopstr's cap pairs badly with input fees.
- **The deciding number:** min fee per swap = `ceil(ppk·k/1000) ≥ 1`
  sat on any fee-charging mint → ≥ 1% of a 100-sat escrow, before any
  compensation.

## Process notes (spike discipline)

- fee_pred.md committed (`105baf2`) before the first probe run; the one
  prior slip named there: the brief's "standard arms charge zero
  (likely)" was overturned for ns during pre-prediction config research
  (settings source), before any measurement.
- **Probe bug (run 1, archived as `…-run1-nestedtag-probebug.jsonl`):**
  the lock builder emitted `["pubkeys",[pk,pk]]` (nested) instead of
  bid_escrow's flattened `["pubkeys",pk,pk]` — every locked cell failed
  with witness/tag errors, and the Shopstr cells silently vanished (a
  single 100-sat proof is impossible; amounts are powers of two). Fixed
  (flatten + `[64,32,4]` decomposition), full re-measure. Bonus texture
  from the bug itself: the same malformed tag draws
  `"witness data not allowed without a spending condition"` (ns-0.20.3)
  vs `"malformed NUT-10 secret: invalid tag"` (ns-0.21.0) — both 11000.
- No new divergences vs census/spec; no registry change. No real
  Lightning funding (FakeWallet arms only).

## Reproduce

```bash
# standard arms (host-network, FakeWallet):
/usr/bin/python3 tools/nut_support.py --host-network --keep-containers
# fee arm: cdk-mintd 0.18.2, config.toml [info] input_fee_ppk = 1000
#   (docker run ... cashubtc/mintd:0.18.2 cdk-mintd -w /data, after
#    `config init --new-mint --file config.toml`)
/usr/bin/python3 experiments/bid-escrow/fee_probe.py \
  ns-0.20.3=<url> ns-0.21.0=<url> cdk-0.18.1=<url> cdk-0.18.2=<url> \
  cdk-0.18.2-fee=<url> --jsonl out.jsonl
```

---

# FINDINGS — Spike 3: §9.7 HTLC pool-sig refund PRE-expiry (the unmeasured cell)

*2026-11-29 (same day, third lane). Arms: the 4 standard arms (same
recipe: `tools/nut_support.py --host-network --keep-containers`,
FakeWallet bolt11/sat). Driver: `experiments/bid-escrow/s97_probe.py`
(reuses bid_escrow's `htlc`/`htlc_wit`/`sign` helpers and MGV stack).
Raw JSONL: `artifacts/s97-20261129-run{1,2}.jsonl` — two independent
full passes, identical verdicts and identical verbatim error
identities, zero drift, zero re-measures (no prediction mismatch ever
fired). Frozen predictions: `s97_pred.md`, committed `daa5683` before
the first probe run. No real-Lightning funding.*

## The §9.7 question

The conference-demo §9.7 cell, never measured before: an HTLC lock
(`data`=H(preimage), pool `[buyer, runner, arbiter]`, `n_sigs`=1 +
preimage, `refund`=[buyer], locktime FUTURE) — can BUYER+ARBITER (2
pool signatures, NO preimage, NO refund key) spend it BEFORE
locktime? If yes, an arbiter could co-sign refunds pre-expiry and
§2.3's locktime-margin rule would be an optimization; if no, the
margin rule is mandatory.

## Verdict: **MARGIN-MANDATORY**

No arm accepts a 2-pool-sig pre-expiry spend. The refund pathway is
closed until `locktime` passes on every audited release; the dispute
flow MUST wait out the locktime margin. No arm lets the arbiter
co-sign a pre-expiry refund.

## Cell matrix (runs 1+2, identical; ACC/REJ = swap verdict)

| cell | construction | ns-0.20.3 | ns-0.21.0 | cdk-0.18.1 | cdk-0.18.2 | pred |
|---|---|---|---|---|---|---|
| S97-A | FUTURE lock, `{"signatures":[s_buy,s_arb]}` natural shape | REJ | REJ | REJ | REJ | REJ |
| S97-B | FUTURE lock, `{"preimage":"","signatures":[s_buy,s_arb]}` (H6 shape) | REJ | REJ | REJ | REJ | REJ |
| S97-C | control: PAST lock, empty-preimage + buyer refund sig | ACC | ACC | ACC | ACC | ACC |
| S97-D | control: FUTURE lock, preimage + 1 pool sig (C4 settle) | ACC | ACC | ACC | ACC | ACC |

S97-B was the genuinely unmeasured cell: banked H4 (pre-expiry REJ)
used the *natural* witness shape (d6 fallthrough on cdk), and banked
H6 (empty-preimage ACC) was *post*-expiry. Measured here for the first
time with the C8/H6 shape at FUTURE locktime.

## Error identities (verbatim, both runs)

| cell | Nutshell/0.20.3 | Nutshell/0.21.0 | cdk-mintd/0.18.1/0.18.2 |
|---|---|---|---|
| S97-A | `400 {"detail":"no HTLC preimage provided","code":11000}` | same | `400 {"code":50000,"detail":"Secret is not a HTLC secret"}` (d6 fallthrough) |
| S97-B | `400 {"detail":"no HTLC preimage provided","code":11000}` | same | `400 {"code":50000,"detail":"Preimage must be exactly 32 bytes (64 hex characters)"}` |

## Mechanics (why the cell must fail everywhere)

- **Nutshell (both):** the refund `SpendPath` is only *constructed*
  when `locktime < now` (conditions.py `_get_spending_requirements`);
  pre-expiry only the primary path exists, and it demands a matching
  preimage before pool sigs are counted. Wire: "" and a missing
  preimage field are the SAME condition ("no HTLC preimage provided")
  — empty-string normalization, so the H6 workaround shape gains
  nothing pre-expiry (it only helps post-expiry parsing on cdk).
- **cdk (0.18.1/0.18.2):** unexpired locktime routes to the
  preimage-verification branch; the natural no-field witness dies in
  the d6 P2PKWitness fallthrough, and the empty-string preimage dies
  on a length check (`Preimage must be exactly 32 bytes…`) before the
  hash compare. The refund branch requires `now >= locktime`.
- Both controls hold on all 4 arms: post-expiry the buyer refund
  works (S97-C — including the combined pool+refund lock on cdk,
  previously only measured on refund-only locks), and the settle path
  (preimage + 1 pool sig) is NOT locktime-gated (S97-D).

## Spec consequence

§2.3's locktime-margin rule is a **hard requirement** on the current
released arm set (ns 0.20.3/0.21.0, cdk 0.18.1/0.18.2): a disputed
escrow cannot be settled by arbiter co-signature before expiry; the
72h-margin wait is mandatory. The bidbook dispute flow must plan
around the locktime, not around an arbiter fast-path. Error-identity
texture for the registry: cdk's S97-B answer is a *length* check
(empty preimage ≠ 64 hex chars) rather than a hash mismatch — an
identity distinct from C2/C9's `Preimage does not match`.

## Process notes (spike discipline)

- s97_pred.md committed (`daa5683`) BEFORE the first probe run; all 8
  §9.7 verdicts (4 cells × 2 judgment cells A/B + controls) matched.
- Prediction-honesty note: 3 of the 8 predicted *error strings* were
  off (I predicted ns-0.20.3 "HTLC requires preimage for main path."
  and ns-0.21.0 "HTLC preimage does not match." for S97-B from source
  reading; the wire normalizes ""→missing on both ns arms, and cdk
  length-checks before hash-comparing). Verdicts and mechanisms were
  as predicted; identities are the measurement, per house rule.
- No probe bugs; no re-measures; no new divergences vs census/spec
  (S97-A on cdk re-confirms the registered d6 fallthrough verbatim);
  no registry change. No `divergences/` doc warranted.

## Reproduce

```bash
/usr/bin/python3 tools/nut_support.py --host-network --keep-containers
/usr/bin/python3 experiments/bid-escrow/s97_probe.py \
  ns-0.20.3=<url> ns-0.21.0=<url> cdk-0.18.1=<url> cdk-0.18.2=<url> \
  --jsonl out.jsonl        # URLs from research/mint-nut-support.json
```
