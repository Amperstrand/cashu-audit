# cdk 0.18.8 — NUT-impact digest

Released: 2026-12-11 · range `v0.18.7..v0.18.8` · 6 commits · generated 2026-12-11 by `tools/release_digest.py`
Maps to arms: cdk 0.18.x

## NUTs touched → tracker cards to re-check

_(no NUT-referencing commits or nut-named paths in range)_

## Hot zones (top-level paths by file-touch count)

| Zone | touches |
|---|---|
| `crates/cdk-common/src` | 3 |
| `Cargo.lock` | 2 |
| `Cargo.lock.msrv` | 2 |
| `Cargo.toml` | 2 |
| `fuzz/Cargo.lock` | 2 |
| `crates/cdk-axum/src` | 2 |
| `CHANGELOG.md` | 1 |
| `bindings/kotlin/gradle.properties` | 1 |
| `crates/cdk/src` | 1 |

## Commit subjects (newest first)

- `0c08282a` 2026-12-10 chore(deps): bump LDK crates to 0.2.9
- `f975d75f` 2026-12-10 Merge PR #3128: [Backport 0.18.x] chore(deps): bump LDK crates to 0.2.9
- `0bca4cb2` 2026-12-10 fix(cdk-axum): bound WebSocket message size and stream request parsing
- `3b06c849` 2026-12-10 fix(cdk): deduplicate subscription topics and bound backfill work
- `e3f0c879` 2026-12-10 chore: bump version to v0.18.8
- `4defb491` 2026-12-11 Merge PR #3131: Chore bump 0 18 8

## Release notes (verbatim)

_source: https://github.com/cashubtc/cdk/releases/tag/v0.18.8_

## [0.18.8](https://github.com/cashubtc/cdk/releases/tag/v0.18.8)

### Added

- cdk-common: `Subscriber::is_closed` and `Subscriber::closed` report when the subscription has been cancelled or its channel closed, so backfill work can stop early ([thesimplekid]).

### Changed

- cdk-ldk-node: Updates `ldk-node` to 0.7.1, `lightning` to 0.2.9, `lightning-invoice` to 0.34.9, `lightning-types` to 0.3.9, `lightning-liquidity` to 0.2.9, and `lightning-persister` and `lightning-transaction-sync` to 0.2.8 (#3128) ([thesimplekid]).

### Fixed

- cdk-axum: WebSocket messages and frames larger than 512 KiB are rejected and the connection is closed. Requests are parsed without building an intermediate `serde_json::Value` or copying the incoming text frame ([thesimplekid]).
- cdk-common: Repeated filters in a subscription request are deduplicated, keeping their original order; invalid filters are still rejected ([thesimplekid]).
- cdk: Subscription backfill stops when the client unsubscribes or disconnects, apart from payment checks already in flight, and the mint runs at most 32 backfills concurrently ([thesimplekid]).
