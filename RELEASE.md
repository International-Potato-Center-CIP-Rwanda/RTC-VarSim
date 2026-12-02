# RTC VarSim release status

## RTC VarSim v1.1.0 — 2026-12-02

Production handover is described in DEPLOY.md and CHANGELOG.md. Source code and runtime data are distributed separately. No runtime archive or internal catalogue belongs in GitHub or a release attachment. The data package is transferred manually through OneDrive; the server must remain private while it uses internal catalogues.

- Production settings read secrets, allowed hosts and external data/output paths from the environment; WhiteNoise serves assets with DEBUG disabled.
- Pinned dependencies, Linux Gunicorn and Windows Waitress launch instructions, plus an optional non-root Docker image.
- Read-only runtime bundle builder, SHA-256 verification, safe installer and readiness checks; internal catalogues are isolated in the separate private data package.
- Research calculations and original data are unchanged.
- Validation: fresh Windows environment and runtime installation; HTTPS/Waitress checks of the four map APIs; Kabode in November gives 34,778 cells at 3/3. The page was also opened successfully in production by the project owner.
- Software tests: 112 counted, 108 passed, four private-data integration checks skipped; no failures or errors. Sensitive-information scan: 86 files, zero alerts before release metadata refresh.
- Linux/Gunicorn and Docker execution remain to be validated on the CIP target server. The CIP team must configure private access and its trusted HTTPS proxy before deployment.

The checks below describe the historical v1.0.0 publication. The v1.0.0 tag and release remain unchanged.

## RTC VarSim v1.0.0 (published)

Published on 2026-11-19 to the public CIP Rwanda repository.

- Release: [RTC VarSim v1.0.0](https://github.com/International-Potato-Center-CIP-Rwanda/RTC-VarSim/releases/tag/v1.0.0)
- Release commit: [42913fd54e69ee2d89d003fad0193bb3073f0a0d](https://github.com/International-Potato-Center-CIP-Rwanda/RTC-VarSim/commit/42913fd54e69ee2d89d003fad0193bb3073f0a0d)

## History and tag

The release commit has the supervisor's initial commit
06855f0a3ce2bff219372d83b751e4be5f6188eb as its direct parent.
The README retains the phrase:
Spatial variety best bet location mapping

The annotated tag v1.0.0 remains fixed on the release commit above.
Documentation corrections on main do not move or recreate this tag.
No force push or history rewrite was used. The separate shared GitHub connection was not changed.

## Source-only scope

The release contains exactly 74 reviewed source, test, license and documentation files.
No data/ directory, tolerance catalogue, RAB catalogue or overlay, unpublished trial
workbook, variety-source inventory, validation table, raster, research PDF,
environment, credential or personal path is included. The public guide PDF and JSON
are also excluded. Runtime file paths and fabricated temporary test fixtures are
not bundled research data. A source-only clone needs authorized local inputs.

Reference tests construct deliberately fabricated records in temporary directories;
they do not require or reproduce the external guide or internal catalogues.
RELEASE_MANIFEST.txt records working-copy byte checksums, excluding its own hash.
Text-file bytes can vary with Git line-ending conversion. The tagged release keeps
its original manifest; documentation updates refresh the manifest on main only.
Original archive provenance remains in PROVENANCE.json.

## Completed publication checks

- Publication account authentication and repository write permission confirmed.
- 103 software tests counted: 99 passed, four explicitly skipped because private
  integration inputs are absent; zero failures or errors.
- Sensitive-information scan: 74 files checked, zero alerts.
- JavaScript syntax, Git whitespace checks and executable-structure comparisons passed.
- All 74 remote blob identities matched the approved commit.
- Main, annotated tag target, published release title and author were verified.
- No research-data builder or application server was run.
