# cdk 0.18.7 — NUT-impact digest

Released: 2026-12-08 · range `v0.18.6..v0.18.7` · 2 commits · generated 2026-12-09 by `tools/release_digest.py`
Maps to arms: cdk 0.18.x

## NUTs touched → tracker cards to re-check

_(no NUT-referencing commits or nut-named paths in range)_

## Hot zones (top-level paths by file-touch count)

| Zone | touches |
|---|---|
| `crates/cdk-cln/src` | 2 |
| `CHANGELOG.md` | 1 |
| `Cargo.lock` | 1 |
| `Cargo.lock.msrv` | 1 |
| `Cargo.toml` | 1 |
| `bindings/kotlin/gradle.properties` | 1 |
| `fuzz/Cargo.lock` | 1 |

## Commit subjects (newest first)

- `e9e2e6ef` 2026-12-08 fix(cln): validate fetched bolt12 invoice amount
- `c83848ae` 2026-12-08 chore: bump version to v0.18.7

## Release notes (verbatim)

_source: https://github.com/cashubtc/cdk/releases/tag/v0.18.7_

## [0.18.7](https://github.com/cashubtc/cdk/releases/tag/v0.18.7)

### Summary

Version 0.18.7 validates the amount of BOLT12 invoices fetched by the CLN backend.

### Fixed

- cdk-cln: A BOLT12 invoice returned by `fetchinvoice` must match the requested amount; a melt whose invoice amount differs fails with `Bolt12InvoiceAmountMismatch` ([thesimplekid]).
