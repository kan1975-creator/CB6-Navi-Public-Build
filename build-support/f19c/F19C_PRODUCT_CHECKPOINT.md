# F19C product work checkpoint (2026-12-15 JST)
Repository: kan1975-creator/CB6-Navi-Public-Build
Branch: cb6-f07a-arm64-isolated
Fixed specification commit: acb66fb181598d8ae624182254ed4eefe2e053ee
Fixed CoMaps: 7113ccb5f086183f8884b2aa4e58c987466b6704
Inherited: Run49454711036 / Job152236690307 / Artifact16840388017 (no original log re-download); F14 Artifact16752542197; existing PASS not retested.
Source: Run49457599569 / Artifact16840731276 / sha256 018ed82ccd8f1794133b8454a06b3f60be544c1acad3f93587e0adf467caafdf.
Native regression: Run49457794167 / Job152247066049 SUCCESS / Artifact16841092847 / 1178018 bytes / sha256 94c48dc947cc6fa18ddae7bf0ba088c2c2909030943a1f286d79368273535e87.
Actual long corridor: certified free segments 20, paid 0, forbidden 0, ETA 10745.9 sec. Only the formerly failing test ran.
Product original integration: Run49458502537 / Job152249442283 / Artifact16842303600 / 3165585 bytes / sha256 f6d76a86433970ea0732c99f19dc2738f2beb1139b9e7109510ae17fd2b59308. Native host harness exit 0; route 0 mask13 distance128379 ETA9609.73; route 1 mask2 distance135116 ETA10745.9; explicit policy1 and policy2 reroute status0; paid zero; cancellation/restoration PASS. Distinct=2, no fabricated third route. 6 ARM64 C++ units PASS; JNI Framework.cpp standalone include missing vulkan_wrapper.h FAIL, dedicated retry only.
Original patch commit 89dd90fbf4389730cf72e42e2e35ca068a229ba1, test commit 3d69ab6e686fa1e37084ec866fbd2f6a0127cc27.
Supplemental retained path patch commit 1aedae58903c45403b9587ff28bf0ae86ed4601e; strict test commit aa8d441fafa24b1b17f2217e8466ba01ef98c306. Run49459283979 / Job152252042535 SUCCESS. Artifact16840978964 / 2002669 bytes / sha256 7a249202ffa59b8c406714e4d1a54665b8356542432ca4cf0593fe3c7eeb8312. Strict three independent saved MWM geometries PASS; route 0 mask5 distance128379 ETA9609.73 segments2048, route 1 mask2 distance135116 ETA10745.9 segments1723, route 2 mask8 distance139730 ETA10752.7 segments1858. All 3 supplemental modified native translation units ARM64 PASS. No paid segments, required policy coverage mask15.
JNI-only retry workflow commit 769ccf707a47df8f4135d8c20c64db1227b9f830; Run49459980420 / Job152254353907 SUCCESS; Artifact16842930073 / 537221 bytes / sha256 c7b6792e4f3647664657e680173f02f8b239cfd179291dac7e8ecffa9d660b21. ELF64 AArch64 relocatable. All 7 original native changed units now PASS.
Java-only guarded compile workflow commit 3827657a0eeed4d70e9ac213922faf0c886ba562; Run49460341299 / Job152255548009 in progress.
No paid Actions, no original MWM download, no index regeneration, no APK, no rerun of previous PASS tests. Actual Android UI visual/tap verification not claimed. Java parser syntax checked locally; full Java compile pending. Gate inherits F14 exact 261101 Hokkaido four regions car/toll avoidance on/motorway avoidance off/no guide track. Distinctness is actual directed path identity; policy overlap shares geometry and color. Bounded IC search not proof of global optimum.

Authoritative applied source ZIP inside Artifact16840978964: F19C_PRODUCT_CHANGED_SOURCE.zip, 149794 bytes, sha256 edac1ce0a4ae59b7fd769639886e1766141b59547eca1a00a2dce60c58999440; 14 changed paths. All content matches local revisions, 4 paths differ only by an extra trailing blank line in local copies; use archive bytes as authority.
