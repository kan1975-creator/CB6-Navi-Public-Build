# F19C signed ARM64 APK continuation
2026-12-15 JST
- Branch cb6-f07a-arm64-isolated; inherited verified checkpoint d09fcaf51356cc6e22f5891b0045ebe43786b5ba
- Exact product source Artifact16840978964 / F19C_PRODUCT_CHANGED_SOURCE.zip / 149794 bytes / SHA256 edac1ce0a4ae59b7fd769639886e1766141b59547eca1a00a2dce60c58999440 (14 files).
- Inherited actual route PASS Artifact16841092847; exact 3 routes and supplemental C++ PASS Artifact16840978964; JNI ARM64 PASS Artifact16842930073; SDK/application Java compile PASS Artifact16843190553. Do not rerun those validations.
- Original F15 signed ARM64 build workflow and F14/F13 source + R3N prior signed APK asset handoff reused. Existing packaged World MWM and generated atlases restored from saved APK, no external MWM download and no index generation.
- F19C verify script commit a6a9c5926573c398e8d27ef152571e6a8ed1f480. Actual Unity/ARM64 compile/link, signatures/ABI/package, exact 14-file source and JNI + guard markers, exact packaged asset comparison.
- Workflow registration 2c10865484e9818cabd48874a8b0bc9e6e09f8ca; Run49462457880 / Job152262631380 started. Public repo standard ubuntu-24.04 only, no feature tests, no paid runners.
- New APK not yet confirmed. Do not claim until run and artifact verification. Real-device UI acceptance remains separate.
