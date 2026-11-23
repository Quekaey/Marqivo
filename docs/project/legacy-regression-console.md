# MARQIVO legacy regression console verification

**Verified:** 23 November 2026  
**Roadmap item:** ENG-009

The inherited MoneyPrinterTurbo Streamlit/task foundation remains the internal
regression console while MARQIVO adapters are extracted.

The focused legacy suite covered configuration, task state, task execution,
task managers, video controllers, WebUI task behavior, cache management, and
material caching. Result:

- 229 tests passed;
- 81 subtests passed;
- 7 tests skipped by their existing environment guards;
- 1 upstream Starlette/httpx deprecation warning;
- elapsed time: 47.47 seconds.

No legacy production module was changed to make this suite pass. New MARQIVO
packages remain additive and the existing Streamlit workflow continues to use
its established services.

