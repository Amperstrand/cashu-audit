# cdk 0.18.4 — NUT-impact digest

Released: 2026-11-30 · range `v0.18.3..v0.18.4` · 18 commits · generated 2026-12-03 by `tools/release_digest.py`
Maps to arms: cdk 0.18.x

## NUTs touched → tracker cards to re-check

| NUT | commits touching it |
|---|---|
| NUT-02 | 4a26ec93 |
| NUT-10 | 41f3b4d9 |
| NUT-11 | fe815843 |
| NUT-14 | 9efea594, a725fbeb, fe815843 |

## Hot zones (top-level paths by file-touch count)

| Zone | touches |
|---|---|
| `crates/cashu/src` | 8 |
| `crates/cdk/src` | 3 |
| `Cargo.lock` | 2 |
| `Cargo.lock.msrv` | 2 |
| `CHANGELOG.md` | 1 |
| `Cargo.toml` | 1 |
| `bindings/kotlin/gradle.properties` | 1 |
| `fuzz/Cargo.lock` | 1 |
| `crates/cdk-http-client/Cargo.toml` | 1 |
| `crates/cdk-mintd/src` | 1 |

## Commit subjects (newest first)

- `4a26ec93` 2026-11-15 fix(cashu): reject ambiguous short keyset IDs
- `e69ba376` 2026-11-15 fix(wallet): reject repeated proofs in receive_proofs
- `9a14eb41` 2026-11-15 fix(wallet): unblind melt change with the blanks' keyset
- `a230500d` 2026-11-16 Merge pull request #2898 from cashubtc/backport-2861-to-v0.18.x
- `3d98c134` 2026-11-16 Merge pull request #2899 from cashubtc/backport-2867-to-v0.18.x
- `7806b793` 2026-11-16 Merge pull request #2900 from cashubtc/backport-2753-to-v0.18.x
- `a725fbeb` 2026-11-22 fix(cashu): accept signature-only HTLC refund witnesses
- `ea3d630c` 2026-11-23 Merge PR #2985: [Backport v0.18.x] Allow HTLC refunds with signature-only witnesses
- `41f3b4d9` 2026-11-24 fix(cashu): reject duplicate spending condition tags
- `9efea594` 2026-11-24 fix(cashu): fall back to the HTLC refund path when the receiver path fails
- `fe815843` 2026-11-24 test(cashu): cover the HTLC refund path with a valid preimage
- `dd435a99` 2026-11-24 Merge PR #2995: [Backport v0.18.x] fix(cashu): reject duplicate spending condition tags
- `9e140c90` 2026-11-24 Merge PR #2996: [Backport v0.18.x] fix(cashu): fall back to the HTLC refund path when the receiver path fails
- `bc1bc151` 2026-11-26 fix(mintd): compile BDK fee defaults without CLN or LND
- `588b1c98` 2026-11-26 Merge PR #3021: [Backport v0.18.x] fix(mintd): compile BDK fee defaults without CLN or LND
- `ef8980c6` 2026-11-30 fix(http-client): use bundled roots for WebSockets on iOS and Android
- `a15be951` 2026-11-30 Merge PR #3035: [Backport v0.18.x] fix(http-client): use bundled roots for WebSockets on iOS and Android
- `5fdc5db0` 2026-11-30 chore: bump version to v0.18.4

## Release notes (verbatim)

_source: https://github.com/cashubtc/cdk/releases/tag/v0.18.4_

## [0.18.4](https://github.com/cashubtc/cdk/releases/tag/v0.18.4)

### Summary

Version 0.18.4 fixes HTLC refund spending, rejects duplicate spending condition tags and ambiguous short keyset IDs, and corrects wallet handling of melt change after a keyset rotation and of repeated proofs on receive. It also fixes `cdk-mintd` builds that enable BDK without CLN or LND.

### Fixed

- cashu: Short keyset IDs resolve only when they match a single full V2 keyset ID, as required by NUT-00; ambiguous matches return `AmbiguousShortKeysetId` instead of the first match. Full IDs and repeated metadata for the same keyset still resolve (#2861) ([thesimplekid]).
- cashu: Spending conditions that repeat a `locktime`, `pubkeys`, `refund`, `sigflag`, `n_sigs`, or `n_sigs_refund` tag are rejected with `DuplicateTag` instead of using the first occurrence (#2888) ([robwoodgate]).
- cashu: Expired HTLCs can be refunded with a signature-only witness that carries no preimage (#2641) ([Arthur031221]).
- cashu: HTLC verification falls back to the refund path when the receiver path fails, so an expired HTLC can be spent with refund signatures, or as anyone-can-spend, even when the witness also carries a valid preimage (#2894) ([amartya1523]).
- cdk: Melt change is unblinded with the keyset the blank outputs were created for rather than the keyset active at finalization, so change remains usable when the keyset rotates during a melt (#2753) ([robwoodgate]).
- cdk: `receive_proofs` rejects repeated proofs before the receive saga starts, so nothing is reserved or recorded for a request the mint would reject (#2867) ([lorenzolfm]).
- cdk-mintd: Builds with the `bdk` feature but without `cln` or `lnd` compile again; the shared fee defaults are available to the BDK backend (#2846, #3020) ([thesimplekid]).
