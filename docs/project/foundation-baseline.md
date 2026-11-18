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
- [ ] Python 3.11 and `uv` toolchain installed.
- [ ] Locked dependencies installed successfully.
- [ ] Compile and lint checks completed.
- [ ] Full automated suite completed.
- [ ] Native FFmpeg rendering tests completed.
- [ ] Reference generation scenarios completed.

## Upgrade procedure

1. Fetch the upstream remote without pushing.
2. Create `upgrade/moneyprinterturbo-vX.Y.Z` from the current MARQIVO main branch.
3. Compare the new upstream release with the previous immutable snapshot tag.
4. Port engine changes through the MARQIVO adapter boundary.
5. Run the baseline, contract, security, and reference-generation suites.
6. Record accepted upstream changes in a new architecture or upgrade note.
7. Create a new immutable upstream snapshot tag only after provenance is verified.
