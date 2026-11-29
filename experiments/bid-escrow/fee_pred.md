# Frozen predictions — input-fee economics on locked escrow (§7.1)

*Written and committed BEFORE the first swap probe run (2026-11-29).
Discipline note on order (name any slip, per repo rule): config research
done pre-prediction = NUT-02 spec text (fees: per-input ppk, sum+ceil,
`sum(inputs) - fees == sum(outputs)`, wallets MUST account), cdk-mintd
v0.18.2 `example.config.toml` (knob `[info] input_fee_ppk`), nutshell
`cashu/core/settings.py` (`mint_input_fee_ppk` **default=100**), and one
wire read of `/v1/keys` on the fee arm ONLY (knob verification during
bring-up — advertised `input_fee_ppk: 1000` confirmed; no swap behavior
measured). Prior from the brief said "if the standard arms charge zero
(likely)" — the nutshell settings default already overturns that prior
for the ns arms before any measurement. Named slip: none beyond that
prior being wrong at config-research time.*

Arms: ns-0.20.3, ns-0.21.0, cdk-0.18.1, cdk-0.18.2 (standard
conformance-v2 recipe, expected ppk: ns=100, cdk=0) + **cdk-0.18.2-fee**
(`[info] input_fee_ppk = 1000` → 1 sat/input).

Fee arithmetic under test (NUT-02:39-56): `fees = ceil(sum_ppk/1000)`,
per input, keyset-scoped; enforced as `sum(inputs) - fees == sum(outputs)`.

## Predictions

| # | cell | prediction |
|---|---|---|
| ADV | advertised `input_fee_ppk` on `/v1/keys` | ns arms: **100** (settings default); cdk arms: **0**; cdk-fee arm: 1000 |
| B1 | plain unlocked swap, output == input (amount 2) | zero-fee arms ACC; fee arms **REJ** with a balance/fee-flavored 400 (error identity = measurement; I do not trust the exact wording a priori) |
| B2 | plain swap, output == input − fee (from ADVERTISED ppk) | ACC on all arms; the advertised ppk suffices to precompute the fee |
| L1 | 2-of-3 escrow-locked swap, output == input | same as B1: fee arms REJ (fee error, NOT a witness error — fee accounting applies to locked inputs identically; if the error is witness-flavored that is a surprise worth a re-measure) |
| L2 | locked swap, output == input − fee | ACC on all; supplier nets L−fee → **the fee comes out of the locked amount itself: recipient eats it by default** |
| L3 | buyer-pads-lock: lock L+fee, claimer outputs L | ACC on all arms → compensation mode (a) works |
| L4 | spender-pads: locked L + extra unlocked input, outputs = sum−fee | ACC on all arms → compensation mode (b) works (mixed locked+unlocked inputs in one swap) |
| D1 | locked 1-sat token on fee arms (fee 1 sat ≥ amount) | **REJ — unspendable alone**; error identity = measurement. Zero-fee arms: ACC |
| D1b | D1 rescued by claimer adding a 2-sat unlocked input | ACC → token recoverable only with extra funds |
| D2 | locked 100 split into 3 proofs (64+32+4) | fee accrues per input: ns ceil(300/1000)=1, cdk-fee 3; claimer nets 100−fee on fee arms, 100 on zero-fee |
| S1 | Shopstr shape: locked 100, single proof, claimer nets 100−fee | ns: nets **99**; cdk-fee: nets **99**; cdk zero-fee: nets 100. The deciding number: any ppk>0 charges ≥ 1 sat per swap (ceil), i.e. ≥ 1% of a 100-sat escrow |

## Verdict prediction

**MIXED.** The escrow shape itself does not require zero input fees —
NUT-02's fee equation composes with NUT-11 locks (fee is transaction-level,
witness gating orthogonal; L2/L3/L4 predict all compensation modes work,
and the advertised `input_fee_ppk` makes the fee precomputable at lock
time). BUT a hard corner exists at the dust edge (D1: locked amount ≤
per-input fee → token unspendable without external funds), and the
ceil-to-1-sat floor means any fee-charging mint takes ≥ 1% of a
100-sat escrow (S1) — Shopstr's zero-fee requirement reads as a
deployment choice to keep small-escrow economics sane, not a protocol
necessity.

Surprise protocol = re-measure once with fresh secrets/keys before
believing it (N≥2 rule, bid-escrow discipline).
