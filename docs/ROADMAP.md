# MyPicsDB 3 development roadmap

Status: planned work, not a release commitment. Baseline: add-on 0.8.41,
schema 9, source snapshot `89cc1d0874b517a53c105136c9f5f4dff712a2db`.
The current priority is Advanced Metadata Support, based on actual requests
[#23](https://github.com/raffe1234/mypicsdb3/issues/23),
[#21](https://github.com/raffe1234/mypicsdb3/issues/21) and
[#22](https://github.com/raffe1234/mypicsdb3/issues/22).

| Stage | Scope | Dependency |
|---|---|---|
| S0 | Stability, source safety, backup/restore and real Kodi acceptance | Ongoing |
| M0 | Design, test matrix and isolated GitHub test builds | First |
| M1 | Configurable capture-date fallback and undated browsing (#23) | M0 |
| M2 | External XMP sidecars (#21) | M0, M1 |
| M3 | Explicitly named people metadata and search (#22) | M2 |
| M4 | Hierarchical keywords (#22) | M2; coordinate with M3 |
| M5 | Evaluate named facial-region display only, if useful (#22) | M3; optional |

M0 is a documentation and test-distribution preparation stage; no feature,
version or schema change. See [test distribution](BETA_TESTING.md) and
[proposed capture-date design](adr/0006-configurable-capture-date-fallback.md).
The owner reported both M0 workflows green and supplied the CI artifact. Its
manifest and source snapshot were checked for M1 preparation. Confirm that no
publication from the test SHA reached the stable channel. M1 candidate 0.8.42
is prepared for isolated CI; external runtime acceptance remains pending.

## Metadata scope and acceptance

- M1: preserve existing default behaviour; distinguish fallback and unknown
  capture dates, respect mapping, use existing No date and Query Model support.
  Verify both scan and refresh, including existing indexed photographs and UI.
- M2: read-only Kodi VFS sidecars (`image.jpg.xmp` and `image.xmp`), documented
  deterministic matching and field precedence, correct replacement/removal,
  bounded parsing, offline/error safety, fingerprint and scan/resume behaviour.
  Determine migration needs before coding; test both DB engines and NAS I/O.
- M3: explicit MWG and Microsoft named people metadata, separate person relations,
  People browsing and combined Query Model filters. No recognition/biometrics.
- M4: digiKam TagsList and Lightroom hierarchical keywords, preserve full paths
  and existing flat keyword compatibility. Define parent/child filter semantics.
- M5: evaluate Kodi region overlays, orientation and scaling separately. Do not
  block people/keyword support on overlays.

Before each implementation, document semantics, schema impact, failure paths and
fixtures. Changes must be small, read-only on media, and preserve existing queries,
collections, favorites, ratings, source definitions, music and scan state. Test
SQLite and MariaDB, Kodi 21 and 22 where available, and local/SMB sources. Use
versioned migrations with backup/restore on copies if needed. No new release number
until the stage is scoped. A test build is not a stable release.

## Earlier work remains in scope

See [legacy parity and priorities](LEGACY_PARITY.md) for historical context and
outstanding work. Backup/restore, safe catalogue rebuild, report-only duplicates,
Kodi 22 real-world acceptance, localization/accessibility, random diversity when
measured, open map, archive export, legacy import, richer video metadata and a
third-party skin API remain tracked, not cancelled. Also retain canonical country
identity, stock Kodi caption overlay, suspicious GPS diagnostics, broader bounded
raw metadata browsing and targeted playback work only on demonstrated need.
No destructive cleanup, automatic online geocoding during scan/browse, parallel
scanner rewrite, facial recognition or generic playback/skin rewrite.

## Release gates

Design and acceptance criteria; patch/diff checks; verify.py, pytest, CI matrix,
MariaDB, package build and Kodi checker; data-safety checks; isolated GitHub test
artifact; owner and volunteer runtime testing; owner-approved stable release.
Record PASS, FAIL or NOT TESTED separately. Never infer real Kodi acceptance from
unit tests. Preserve the normal stable publication workflow and document remaining
limitations. See [test distribution](BETA_TESTING.md).
