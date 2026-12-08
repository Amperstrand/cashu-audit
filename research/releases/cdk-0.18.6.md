# cdk 0.18.6 — NUT-impact digest

Released: 2026-12-07 · range `v0.18.5..v0.18.6` · 2 commits · generated 2026-12-08 by `tools/release_digest.py`
Maps to arms: cdk 0.18.x

## NUTs touched → tracker cards to re-check

_(no NUT-referencing commits or nut-named paths in range)_

## Hot zones (top-level paths by file-touch count)

| Zone | touches |
|---|---|
| `Cargo.lock` | 2 |
| `Cargo.lock.msrv` | 2 |
| `Cargo.toml` | 2 |
| `fuzz/Cargo.lock` | 2 |
| `CHANGELOG.md` | 1 |
| `bindings/kotlin/gradle.properties` | 1 |
| `fuzz/Cargo.toml` | 1 |

## Commit subjects (newest first)

- `dce1e724` 2026-12-07 chore(deps): bump serde_json, rustls, url, and negentropy
- `fd3c45fb` 2026-12-07 chore: bump version to v0.18.6

## Release notes (verbatim)

_source: https://github.com/cashubtc/cdk/releases/tag/v0.18.6_

## [0.18.6](https://github.com/cashubtc/cdk/releases/tag/v0.18.6)

### Summary

Version 0.18.6 raises the minimum `serde_json` version to 1.0.157.

### Changed

- workspace: Requires `serde_json` 1.0.157 or later and updates the stable, MSRV, and fuzz lockfiles to match ([thesimplekid]).
