# ADR 0006: Configurable capture-date fallback

- Status: implemented in 0.8.42 test candidate; CI and runtime acceptance pending
- Date: 2026-12-15
- Baseline: add-on 0.8.41, schema 9 (no migration proposed for M1)

## Context and decision proposal

`scanner.py` assigns file mtime to missing dates for pictures and videos;
`metadata_refresh.py` assigns the same fallback for still pictures. `taken_at`
and `taken_source` are nullable. `Catalog.undated_summary()` and
`pictures_without_date()` and Query Model `taken_date` null/range predicates
already exist. The settings and mapping signature determine unchanged-file
skipping and checkpoint compatibility. `views.py` also substitutes
`discovered_at` in both `_media_item` and `_finish_native_picture_directory`;
this would disguise unknown capture dates even after the scanner is fixed.

Propose `use_file_mtime_fallback` (default true), typed and localized, for still
pictures. Keep current video date behaviour. Respect the existing mapping
priorities and ignore rules; this switch does not reject digitalization dates
explicitly mapped by the user. Share one small date resolution helper between
scanner and refresh. Do not conflate file mtime or catalogue discovery time with
capture metadata. Do not substitute current time for invalid timestamps. Preserve
legacy behaviour with the switch on for valid file mtime, and set both capture
fields to NULL when off and there is no mapped date. Keep the existing fallback
source string for compatibility; expose source/unknown in the existing metadata
inspection UI and localized labels. Do not add a separate date table.

For still pictures, publish the actual indexed `taken_at` (or no date) to Kodi
picture InfoTag and `MyPicsDB3.TakenAt`; do not present discovery as capture time.
Check native slideshow and legacy setInfo path; skip setting an unknown date.
Preserve filename labels, time-of-day, video info and existing discovery-based
non-capture sorting (e.g. Recently added). Explicit capture-date ranges and On
this day exclude NULL; explicit `is_null` and No date include NULL. Do not change
existing query version, schema or unrelated orderings. Test user-hidden menu
settings and rating/source scope.

Add effective setting to `metadata_index_signature()` and inspect typed Kodi
settings, service reload and scan/reindex checkpoint handling. Avoid unnecessary
reindex on upgrade with default true if the existing signature can be preserved
safely (e.g. encode only non-default policy); test both transitions. A changed
setting must invalidate stale checkpoints and prevent unchanged-file skip on the
next compatible scan/explicit refresh. No hidden browse-time rewrite. Document
that indexed values reflect the last successful scan/refresh; no immediate global
change is promised. Do not clear existing metadata merely because a file cannot
be read. Preserve picture IDs, discovery/last_seen semantics and user state.

Default mapping includes EXIF DateTimeDigitized, Image DateTime and XMP CreateDate;
these can be scanning/digitization timestamps. Document how to ignore or reprioritize
those rules when the original capture date is unknown. Do not silently change the
existing defaults. More exact XMP tag provenance is a possible later enhancement;
M1 must at least distinguish metadata-derived, mtime fallback and unknown.

## M1 acceptance matrix (external acceptance pending)

| ID | Fixture / action | Expected |
|---|---|---|
| D01 | Known EXIF DateTimeOriginal + newer file mtime | Mapped timestamp and source win with switch on/off; time of day retained |
| D02 | JPEG without metadata, valid mtime | Default/on: mtime with fallback source; off: NULL date and source |
| D03 | Missing/invalid date, alternative valid mapped source | Respect existing precedence/normalization; no new guess |
| D04 | Digitized/CreateDate only; then ignore relevant mapping rules | Existing mapping honoured; ignored-only case uses policy, not hidden metadata |
| D05 | Scan same unchanged file, on → off → on | Correct reindex/skip, NULL then fallback restored; stable ID, user data |
| D06 | Refresh one picture, folder and whole library | Same date policy; no change to scan last_seen/discovered_at; pause/resume safe |
| D07 | Year/month/day, No date, On this day, Query Model range/is_null and saved smart filter | Unknown excluded from capture ranges and included only in explicit unknown or unrestricted queries |
| D08 | Normal list/widget and native slideshow; modern/legacy Kodi info | No discovery-date masquerading as capture date; source label; known timestamp unchanged |
| D09 | Video without capture metadata, still-image/video mixed source | Existing video mtime behaviour, no playback regression |
| D10 | Rating/favorite/static & smart collections, album representative, Recently added | IDs and state preserved; non-capture discovery ordering not repurposed |
| D11 | Offline/failed read, cancel/resume then setting change | Existing safety and checkpoint behaviour; no false deletion or stale resumption |
| D12 | SQLite and MariaDB, existing schema 9 and fresh DB | Same NULL/filter semantics, no new migration needed |
| D13 | Synthetic metadata-free JPEG, actual OSMC/SMB, separate Kodi test DB | Both toggles and existing images behave as documented; source files unchanged |

Use generated synthetic images/EXIF values in existing test helpers. For later M2
request anonymous XMP examples (both naming conventions, conflicting and removed
fields); for M3/M4 request invented people and hierarchical paths. No private
images needed. Extend existing `test_scanner`, `test_metadata_refresh`,
`test_metadata_mapping`, `test_catalog`, `test_query_model`, Kodi UI/InfoTag tests,
`test_scan_checkpoint`, `test_kodi_typed_settings` and MariaDB integration as
appropriate. Keep sidecar, people and hierarchy implementation out of M1.

## Candidate implementation notes

The settings signature includes the fallback policy only when disabled, retaining
legacy default hashes. Both checkpoint paths use this metadata index signature.
Metadata diagnostics intentionally compares raw fresh extraction (without the
filesystem fallback) against indexed values; existing indexed values only change
after a successful scan or refresh. A total read failure raises an error rather
than clearing existing metadata. The permissive date regex now validates calendar
dates; explicit refresh may be needed for older invalid rows with unchanged policy.
The same test flow is wired into SQLite and MariaDB integration. Shared MariaDB
writers must use matching fallback settings.

Kodi runtime and SMB acceptance remain open (D13); test candidate only. Do not
merge or publish stable until the owner's CI checks and external feedback.
