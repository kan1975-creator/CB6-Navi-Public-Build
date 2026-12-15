# F19C signed ARM64 APK continuation
2026-12-15 JST
- Branch cb6-f07a-arm64-isolated; inherited verified checkpoint d09fcaf51356cc6e22f5891b0045ebe43786b5ba
- Exact product source Artifact16840978964 / F19C_PRODUCT_CHANGED_SOURCE.zip / 149794 bytes / SHA256 edac1ce0a4ae59b7fd769639886e1766141b59547eca1a00a2dce60c58999440 (14 files).
- Inherited actual route PASS Artifact16841092847; exact 3 routes and supplemental C++ PASS Artifact16840978964; JNI ARM64 PASS Artifact16842930073; SDK/application Java compile PASS Artifact16843190553. Do not rerun those validations.
- Original F15 signed ARM64 build workflow and F14/F13 source + R3N prior signed APK asset handoff reused. Existing packaged World MWM and generated atlases restored from saved APK, no external MWM download and no index generation.
- F19C verify script commit a6a9c5926573c398e8d27ef152571e6a8ed1f480. Actual Unity/ARM64 compile/link, signatures/ABI/package, exact 14-file source and JNI + guard markers, exact packaged asset comparison.
- Workflow registration 2c10865484e9818cabd48874a8b0bc9e6e09f8ca; Run49462457880 / Job152262631380 SUCCESS. Public repo standard ubuntu-24.04 only, no feature tests, no paid runners.
- Completed SUCCESS; all 33 workflow steps passed. Actual app:assembleWebRelease BUILD SUCCESSFUL in 8m 17s. Actual routing Unity inclusion, ARM64 CMake mode1 ON, shared library link, linked JNI ChoiceRows/SelectChoice and both F19C information markers verified. Existing 211 packaged assets byte-identical, missing=0 added=0 changed=0. No MWM download/index regeneration or existing route tests. Device acceptance NOT_RUN.

## Saved signed result
- Run49462457880, Job152262631380, build commit 2c10865484e9818cabd48874a8b0bc9e6e09f8ca; SUCCESS.
- Artifact16844176454, CB6_F19C_ARM64_SIGNED_APK, ZIP 118639289 bytes, SHA256 7268c647ce7baa0fd11ad5158bf7bc7941b3c558d7b5ccd6b65af889db5e49dd; expiration 2027-03-15 13:22 JST. ZIP downloaded, digest matched.
- APK CB6_Navi_F19C_ARM64_signed.apk, 156968835 bytes; SHA256 473c6faccf9ab5db94ac1de337a12680243b4864eedde97fb5f4f766385678fb. Extracted bytes and digest matched.
- APK package jp.cb6.navi, versionCode 26090601, versionName 2026.09.06-1, ABI arm64-v8a only.
- Certificate SHA256 0cccc7c349bcc0005f53aa1a58f42b1c8ec6a387513f7c33576390842eac301a; same as prior product, v1 and v2 verified true. Signature PASS.
- Native library SHA256 44849de7af5403ffd325036704c5258f3467ba85cd99e934254cf9fa8cc99003. APK_RESULT.json, F19C_ACTUAL_PRODUCT_MODE1_BUILD.json, F19C_PACKAGED_ASSET_COMPARISON.json preserved in Artifact.
- Device acceptance NOT_RUN: install/update, three distinct colored routes on former failing corridor, panel selection, route-line selection and guidance/reroute remain to be observed on actual CB6. Recommended/general may be identical and share geometry; distinct third certified-free alternate generated for previously validated corridor. Do not claim every trip has 3 paths or global IC optimum.
