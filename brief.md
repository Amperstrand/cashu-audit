# Spike: input-fee economics on locked escrow (the §7.1 open question)

You are an Amperstrand audit lane in a dedicated worktree of the
cashu-audit repo. Deliverables commit to THIS branch
(spike/escrow-fees). Hard budget: ~40 minutes. No gh writes, no
files outside this worktree.

## PACING ADDENDUM (shared provider quota, 3 sibling lanes live)

`sleep 90` before your FIRST tool call. On "Rate limit reached":
commit whatever exists, exit with `RESULT fees=rate-limited-parked`.

## Goal

Answer the one measurement the bid-escrow spike did NOT take (its
FINDINGS.md "Bidbook implications" + docs/08 §7.1 of the bidbook
repo): is the "input fees break locked-fee economics" constraint
FUNDAMENTAL or a deployment choice? Shopstr requires zero-input-fee
mints and caps P2PK escrow at 100 sats; nobody has measured what
actually happens to a LOCKED (NUT-11 2-of-3) token when a mint
charges input fees.

READ FIRST: experiments/bid-escrow/FINDINGS.md and bid_escrow.py
(just landed — reuse its helpers, arms recipe, and cell conventions),
the MGV helpers in experiments/must-gap-vectors/, and the NUT-02
keyset/input-fee spec text in /root/src/NUTs/ (verify what the spec
actually says about input fees before probing).

## What to measure (frozen predictions first, per repo discipline)

1. BASELINE per arm (ns 0.20.3/0.21.0, cdk 0.18.1/0.18.2, local
   docker via tools/nut_support.py --host-network): what input fees
   do the standard arms charge on (a) plain UNLOCKED swaps,
   (b) locked (2-of-3 witness) swaps? Read the mint's advertised
   fees AND measure the actual swap delta.
2. FEE-CHARGING ARM: if the standard arms charge zero (likely),
   configure ONE cdk-mintd arm WITH an input fee (its config
   supports input fees — read the cdk config docs/source for the
   exact knob; if a knob does not exist at these versions, say so
   and simulate the fee arithmetic in the probe, clearly marked
   SIMULATED). Then re-run the 2-of-3 escrow flows from bid_escrow.py
   against it:
   - Can the locked token be spent (2-of-3 witness) at all when the
     fee exceeds available outputs? What is the error identity?
   - When it CAN be spent: how much less than the locked amount does
     the claimer receive? Where does the fee come from — the locked
     amount itself (recipient eats it) or extra inputs the spender
     must add (spender eats it)?
   - Does the fee make the AMOUNT the buyer locked insufficient to
     pay the supplier's claimed amount (the escrow contract breaks:
     buyer locked 1000, supplier nets 1000 - fee)?
3. The design answer, per arm and per fee mode: is zero-input-fee
   REQUIRED for the escrow shape, or can the spec compensate (buyer
   pads the lock by a fee allowance; spender adds fee inputs;
   coordinator does a fee-aware pre-swap)? What did the measurement
   actually support? Note Shopstr's 100-sat cap in this light: fee
   friction at small amounts?

## Deliverables (this worktree, committed as they exist)

- experiments/bid-escrow/fee_pred.md — frozen predictions BEFORE
  the first probe (same discipline; name any order slip).
- experiments/bid-escrow/fee_probe.py — extends/reuses bid_escrow.py
  helpers; prints the fee matrix; SIMULATED cells clearly marked.
- experiments/bid-escrow/FINDINGS.md — a DATED APPENDED section
  (append discipline — do not rewrite the existing content) with the
  fee matrix, verbatim error identities, and the verdict:
  FUNDAMENTAL | DEPLOYMENT-CHOICE | MIXED, plus the recommendation
  for bidbook docs/08 §7.1 (mint allowlist? fee-allowance padding?
  fee-aware pre-swap?).
- Raw JSONL per run in experiments/bid-escrow/artifacts/.

Containers/workdirs torn down at the end (the previous lane's
pattern). Use /usr/bin/python3. No real-Lightning funding.

## Output contract (final message)

One line: RESULT fees=<FUNDAMENTAL|DEPLOYMENT-CHOICE|MIXED> arms=<n>
findings=<path> — plus the one number that decides §7.1.
