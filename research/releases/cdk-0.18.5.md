# cdk 0.18.5 — NUT-impact digest

Released: 2026-12-05 · range `v0.18.4..v0.18.5` · 7 commits · generated 2026-12-06 by `tools/release_digest.py`
Maps to arms: cdk 0.18.x

## NUTs touched → tracker cards to re-check

_(no NUT-referencing commits or nut-named paths in range)_

## Hot zones (top-level paths by file-touch count)

| Zone | touches |
|---|---|
| `crates/cdk/src` | 4 |
| `crates/cdk-common/src` | 2 |
| `CHANGELOG.md` | 1 |
| `Cargo.lock` | 1 |
| `Cargo.lock.msrv` | 1 |
| `Cargo.toml` | 1 |
| `bindings/kotlin/gradle.properties` | 1 |
| `fuzz/Cargo.lock` | 1 |
| `crates/cdk-redb/src` | 1 |
| `crates/cdk-sql-common/src` | 1 |
| `crates/cdk-integration-tests/tests` | 1 |
| `.github/workflows/dart-publish.yml` | 1 |

## Commit subjects (newest first)

- `155259ab` 2026-12-03 ci: move FFI publish jobs from macos-14 to macos-15
- `b8e31cd2` 2026-12-03 fix(wallet): keep stored proof state when restoring
- `cb706064` 2026-12-04 Merge PR #3074: [Backport v0.18.x] fix(wallet): keep stored proof state when restoring
- `9bbeeb08` 2026-12-05 fix(wallet): check keysets against their IDs when fetching mint metadata
- `e5c29e6d` 2026-12-05 chore: bump version to v0.18.5
- `82854de2` 2026-12-05 Merge PR #3085: [Backport v0.18.x] fix(wallet): check keysets against their IDs when loading mint metadata
- `188e768d` 2026-12-05 Merge PR #3076: chore: bump version to v0.18.5

## Release notes (verbatim)

_source: https://github.com/cashubtc/cdk/releases/tag/v0.18.5_

## [0.18.5](https://github.com/cashubtc/cdk/releases/tag/v0.18.5)

### Summary

Version 0.18.5 fixes wallet restore overwriting the state of proofs the wallet already holds, which could make reserved or pending proofs spendable again. The wallet also verifies keysets against their IDs when loading mint metadata.

### Fixed

- cdk: `restore` inserts only proofs the wallet does not already have, preserving the state and operation ownership of stored proofs; previously an unclaimed sent token or a prepared send became spendable again after a restore. Pending proofs not owned by an operation are released when the mint reports them unspent. Restore totals still count every proof found, including those already stored (#2813) ([amartya1523]).
- cdk: The wallet selects the requested keyset by ID and verifies its keys against the mint's metadata, including when loading cached keys. It refetches invalid cached keysets and rejects conflicting keys for the same ID ([thesimplekid]).
