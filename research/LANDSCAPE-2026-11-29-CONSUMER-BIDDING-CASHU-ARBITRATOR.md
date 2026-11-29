# Consumer standing bids over Cashu — landscape and design publication

Amperstrand, 2026-11-29. This is a dated defensive publication from the
cashu-audit repo. Every element of the design below already exists in
prior art — expired patents, published protocol specs, and live
production systems. We claim no invention, we have filed no patent on
it, and we publish this map so that nobody else can fence the
combination either. The part we care about is operational, not
proprietary: **Cashu plus an arbitrator gives consumers an easy way to
bid for things they want instead of having to hunt for deals.**

Companion research sessions (internal): a live agent-assisted purchase
comparison (Norwegian retail, 2026-11-29) and a patent-landscape spike
whose primary-source citations appear below.

## 1. The idea in one paragraph

A consumer posts a standing, *binding* offer instead of searching:
"running shoes, EU 49, any of models X/Y/Z, 1 080 NOK, valid 24 h".
The offer is fanned to N suppliers by the consumer's agent at
near-zero marginal cost. The binding-ness is not a promise — it is
value locked in escrow (Cashu ecash under a spending condition, or a
Lightning hodl invoice), and it expires by timelock, not by anyone's
opinion. A supplier fills the offer by delivering a conforming item; a
negotiator/arbitrator verifies conformance (deadline, spec, condition)
before escrow releases. Unfilled offers auto-refund at expiry. The
consumer stops hunting bargains and starts writing limit orders for
goods; slack inventory and price dispersion on the supplier side are
what fill them.

## 2. What we do NOT claim

- The concept of buyer-driven conditional purchase offers is expired
  public domain (Priceline/Walker Digital, below).
- The escrow mechanics are published open specs and running systems
  (Cashu NUTs, Mostro, hodl invoices, Hodl Hodl, below).
- Consumer-bid marketplaces exist and have run for a decade
  (Greentoe, below).
- We therefore believe the combination is not robustly patentable
  (obviousness over the combination of expired art and published
  specs; also vulnerable as an abstract business method). We file
  nothing and assert nothing. This document exists to keep it free.

## 3. Prior-art map

### 3.1 Buyer-driven conditional purchase offers — expired public domain

- US5794207A, "Method and apparatus for a cryptographically assisted
  commercial network system designed to facilitate buyer-driven
  conditional purchase offers" (Walker Digital / Priceline; priority
  1996-09-04, granted 1998-08-11). **Expired 2016-09-04.** The
  specification already discloses binding buyer offers fanned to
  multiple sellers, an escrow-account embodiment, binding
  counteroffers, anonymity, and arbitration.
- Continuations US6085169A, US7664672B1, US8082180B2, US8700481B2,
  US8712920B2 — all now expired (family ran 2016-09-04 through
  2017-01-11). Foreign counterparts of WO1998010361A1 (EP0954817,
  JP4803852B2, CA2273176, AU733969B2, CN1244270A) lapsed by
  ~September 2017. No live member identified anywhere in the family.
- Opaque/opportunistic acceptance channels: Hotwire (hidden-vendor
  deals, perishable inventory), Greentoe (live since 2014: customer
  offers routed to a retailer network; the intermediary's anonymity is
  precisely what lets retailers sell below minimum advertised price
  without advertising it).

### 3.2 Escrow and enforcement rails — published and running

- Cashu NUT-10 (spending conditions), NUT-11 (P2PK, multisig), NUT-14
  (hash-lock/preimage conditions with timelocked refunds) — open spec.
- Mostro (live, open source): 2-of-3 Cashu escrow over per-order keys
  (buyer, seller, coordinator/arbitrator). The coordinator holds one
  key, signs only during disputes, and can never unilaterally move
  funds; refund path is a NUT-11 locktime with single-key refund.
  Documented in the crate's CASHU_ESCROW_ARCHITECTURE.md.
- Lightning hodl invoices (Joost Jager): payment committed in-flight,
  released on preimage, expiring by HTLC timeout — i.e., binding
  offers with cryptographic expiry dates.
- Hodl Hodl (live): non-custodial P2P trading with multisig escrow
  and an arbitrator key.

### 3.3 The agentic payments wave (2020–2026) — adjacent, not overlapping

- L402 / LSAT (Lightning Labs, 2020): open HTTP-402 payment/auth
  protocol for machine-to-machine commerce. No patent application
  found.
- x402 (Coinbase, 2025): open HTTP-402 stablecoin payment protocol.
- AP2 (Google, 2025; FIDO-governed since 2026): open agent-payments
  protocol.
- Visa PCT filings, published 2026: WO2026173648A1 "Agentic payments
  and commerce" and WO2026173611A1 "Infrastructure for authenticated
  agentic commerce" (both priority 2025-02-13), WO2026198738A1 "AI
  agent transaction protocol" (priority 2025-03-19). These claim
  user→agent payment mandates, agent certificates/cryptograms, and
  network-side enforcement of spending constraints. **None of them
  claims consumer-posted binding offers or escrowed reverse-bids**;
  "contract" in the Visa filings is a spending mandate, and nothing is
  escrowed. (WO2026213301A1 could not be verified.)
- O4DB (Placanica; SSRN 6329058 + provisionals 63/993,946 and
  63/993,355): demand-initiated commerce with HPKE-encrypted price
  commitments, commitment levels 0–4 (pre-auth hold → PSP escrow →
  ACK-release), anonymous reverse auction, published by its author
  explicitly "to establish prior art". Escrow is delegated to
  regulated PSPs; conformance settlement is a seller ACK; no ecash.
- Cognizant AI Lab's published "deterministic arbiter" design
  (buyer-side mandate, sealed seller bids) and a TDCommons defensive
  publication on binding AI shopping agents to agreed outcomes round
  out the printed art.

## 4. The design (published as prior art)

### 4.1 The standing-bid object

- Spec ladder, coarse-to-fine, exactly like opaque-deal tiers:
  exact SKU → model/any colorway → category + constraints
  ("running shoes, size EU 49, any of X/Y/Z").
- Price anchored to the *measured market floor* (tracked all-time-low
  per venue), not the advertised median — a bid below median but above
  floor fills early and badly.
- Validity window and delivery constraints; quantity.

### 4.2 Binding mechanics over Cashu

- **NUT-11 2-of-3 escrow** (buyer key, supplier key, arbitrator key):
  the bid's funds are locked at posting; expiry is a `locktime` refund
  to the buyer — a missed deadline needs no judge, the timelock
  settles it. The arbitrator signs only in disputes (Mostro pattern).
- **NUT-14 oracle-gated release**: release keyed to a preimage that
  the conformance oracle reveals after verification — settlement
  coupled directly to adjudication.
- **Denomination fork**: BTC-denominated ecash (no licensing of the
  mint as an e-money issuer; the negotiator quotes fiat and manages
  FX) vs fiat-denominated ecash (EUR/NOK units from a negotiator mint
  — consumer-friendliest, but the mint is an e-money issuer or
  partners with one) vs a prepaid-card bridge where value moves only
  when the wallet holder tops up via Lightning. Escrowed buyer value
  is capability-scoped: the bid's blast radius is exactly the bid.

### 4.3 Agents and the oracle

- **Fan-out is the 2026 delta**: in 1996 a buyer-driven offer needed a
  destination marketplace and mass marketing; a consumer's agent now
  delivers one signed bid to every supplier simultaneously at ~zero
  marginal cost. One consumer has the reach that used to require a
  market.
- **LLM conformance oracle**: verifying "is the delivered item the
  bid's item" (model/size/condition, deadline met, evidence: receipts,
  photos, timestamps) is document-matching — a good agent task, and
  the one piece of this architecture that is genuinely unbuilt and
  untested at scale. Inspection-window release respects consumer
  withdrawal rights; escrow binds the buyer's value, not the buyer's
  legal rights.
- **Enforcement philosophy**: timelocks handle deadlines; the judge
  handles conformance only. Non-delivery costs the supplier the
  payment (forfeiture) and optionally a staked collateral (slashing);
  frivolous buyer disputes cost the buyer (fee-split). Reputation is
  signed delivery receipts and only works in repeated games.

### 4.4 Why offers fill: the economic precondition

Measured example (2026-11-29, Norwegian retail): one identical shoe
SKU live-priced across 12+ sellers with a 1 200–2 100 NOK spread
(~880 NOK dispersion), deep discounts concentrated in odd sizes (EU
49). Price dispersion plus odd-lot/perishable inventory slack is the
fill probability driver — the same precondition Walker Digital named
for perishable airline seats in the 1990s. Tight-MAP, fresh-launch,
single-source categories fill rarely; fragmented many-seller
categories fill well.

### 4.5 Reference implementation lineage

- HTTP-402-gated ordering: an order is staged only after the payment
  gate settles (402 → escrow lock → status poll → venue settle) —
  the same state machine with the polarity reversed for buyer-side
  bids (escrowed signed demand instead of a payment demand).
- Conference/task scale demo: posted task ("coffee with sugar, 30
  min") → NUT-11 2-of-3 escrow with timelock expiry → runner claim
  → delivery evidence → oracle conformance check → release or
  refund; planted disputes exercise the arbitration path.

## 5. What is genuinely open (honest gaps)

- Oracle/dispute economics: who eats adjudication cost, and what
  evidence protocol makes "wrong size delivered" cheap to decide.
- Supplier-side bootstrapping: bids are only liquid where suppliers
  are listening; an agent can fan offers but cannot force acceptance.
- Regulatory: fiat-denominated mints are e-money issuers (or must
  partner); the BTC-rail + fiat-quotation variant avoids that at the
  cost of FX management.
- Anonymity-of-acceptance (the MAP-bypass feature) has per-jurisdiction
  legality questions.

## 6. Conclusion

We publish this because the field is being fenced from several
directions at once (Visa's 2025/2026 filings on the agent-mandate
side; O4DB's provisionals on the demand-commitment side), while the
load-bearing art — binding buyer offers, ecash escrow, arbitrators,
consumer bid markets — is all expired, open, or publicly documented.
The unclaimed remainder is narrow and, in our assessment, not worth
fencing: the ecash-native escrow + oracle-gated conformance release +
dual-denomination negotiator. We publish it as prior art, keep it
free, and build the operational thing instead: consumers bidding
instead of hunting.

## References

- https://patents.google.com/patent/US5794207A/en
- https://patents.google.com/patent/US8712920B2/en
- https://patents.google.com/patent/US8700481B2/en
- https://patents.google.com/patent/WO1998010361A1/en
- https://patents.google.com/patent/WO2026173648A1/en
- https://patents.google.com/patent/WO2026173611A1/en
- https://patents.google.com/patent/WO2026198738A1/en
- https://greentoe.com/join-partner-network
- https://venturebeat.com/2014/10/15/greentoes-new-app-lets-you-bargain-with-retailers-without-uttering-a-single-number
- https://cashubtc.github.io/nuts/10/ (spending conditions)
- https://cashubtc.github.io/nuts/11/ (P2PK)
- https://cashubtc.github.io/nuts/14/ (HTLCs)
- https://docs.rs/crate/mostro/latest/source/docs/CASHU_ESCROW_ARCHITECTURE.md
- https://btctranscripts.com/breaking-bitcoin/2019/2019-06-09-joost-jager-hodl-invoices
- https://hodlhodl.com/blog/en/escrow-explained
- https://docs.lightning.engineering/the-lightning-network/l402
- https://cloud.google.com/blog/products/ai-machine-learning/announcing-agents-to-payments-ap2-protocol
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6329058
- https://github.com/dannythecountok/O4DB-protocol
- https://cognizant.com/us/en/ai-lab/blog/deterministic-arbiter-agentic-marketplace
- https://www.tdcommons.org/cgi/viewcontent.cgi?article=14203&context=dpubs_series

Published 2026-11-29 by Amperstrand from the cashu-audit research
sessions. Landscape analysis and design publication, not legal
advice. No patent rights asserted.

## ADDENDUM 2026-11-29 (same day) — the gap claim, stated
axis-precisely

Follow-up verification (Amperstrand research sessions, same day)
requires sharpening this document's gap statement, because two of
the systems surveyed above ARE standing demand — in other domains:

- CoW Protocol buy orders are partially-fillable, limit-priced,
  multi-auction standing demand — in the token domain, backed by
  on-chain allowance rather than escrowed value, settled through a
  solver backend.
- Demand-side bidding in wholesale electricity markets is real and
  deployed — aggregator-level, MWh-scale.

The precise open combination this publication claims, and stands
behind: **consumer-initiated + standing (long-lived, addressable)
+ binding (escrowed value at bid time) + reverse (supply answers
demand), on an open relay fabric.** Buyer-side listings ARE
arriving non-binding: the nostr community's own tracker has the
open question — "NIP-99: no convention for 'want-to-buy' listings"
(nostr-protocol/nips issue #2467, open since 2026-09-16) — and its
proposed want-ad semantics define the price as "the buyer's budget
and explicitly NOT a commitment." BOLT-12 invoice_requests are
buyer-signed but unbacked. Mostro bonds post-take, per-trade. The
escrowed standing consumer bid on relays remains the open lane;
any narrower claim than the five axes above is refutable by the
systems listed here and in the body of this document.
