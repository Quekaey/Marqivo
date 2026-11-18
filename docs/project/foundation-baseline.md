# MARQIVO foundation baseline

**Recorded:** 18 November 2026  
**Foundation:** MoneyPrinterTurbo v1.3.10  
**Upstream:** https://github.com/harry0703/MoneyPrinterTurbo

## Repository policy

- `upstream-v1.3.10-snapshot` identifies the imported MoneyPrinterTurbo source without MARQIVO product additions.
- `upstream` is fetch-only for normal development. MARQIVO changes must never be pushed to the upstream project remote.
- MARQIVO work is committed on the main product history after the imported foundation.
- Future upstream releases are fetched, reviewed, and integrated through a dedicated upgrade branch.
- Upstream changes are not merged blindly into MARQIVO product code.

## Licence obligations

MoneyPrinterTurbo is provided under the MIT License. Copies or substantial portions must retain the original copyright notice and permission notice. MARQIVO-specific code and product assets must not remove or obscure those obligations.

## Baseline verification checklist

- [x] Source version recorded.
- [x] Upstream remote recorded.
- [x] MIT licence retained.
- [x] Local configuration and environment-secret files excluded by `.gitignore`.
- [x] Python 3.11.18 and `uv` 0.13.9 toolchain installed.
- [x] Locked dependencies installed successfully with `uv sync --frozen`.
- [x] Compile and Ruff checks completed.
- [x] Full automated suite completed and exceptions triaged.
- [x] Native FFmpeg 9.0.2 detected and exercised by the suite.
- [ ] Reference generation scenarios completed.

## Verification results

The complete upstream suite was run on Windows with CPython 3.11.18, the
locked dependency set, FFmpeg 9.0.2, and Redis 7. It produced:

- 3,385 passed, 26 skipped, and 3 failed in 1 hour 24 minutes.
- 12,905 subtests passed.
- 86% combined statement and branch coverage.
- The two timing-sensitive failures passed together on an immediate isolated
  rerun (`2 passed in 23.35s`), identifying full-suite resource interference
  rather than a repeatable defect.
- The remaining failure was caused by Windows error 1314 when the test tried
  to create a symbolic link without Developer Mode or elevated privileges.
  The test now skips only for that specific operating-system limitation.

This is the reproducible imported-engine baseline. Reference video generation
remains the final foundation gate before product feature work begins.

## Upgrade procedure

1. Fetch the upstream remote without pushing.
2. Create `upgrade/moneyprinterturbo-vX.Y.Z` from the current MARQIVO main branch.
3. Compare the new upstream release with the previous immutable snapshot tag.
4. Port engine changes through the MARQIVO adapter boundary.
5. Run the baseline, contract, security, and reference-generation suites.
6. Record accepted upstream changes in a new architecture or upgrade note.
7. Create a new immutable upstream snapshot tag only after provenance is verified.
