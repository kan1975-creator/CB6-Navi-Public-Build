# F19H Hokkaido speed fallback – ARM64 validated

- Fixed CoMaps: `7113ccb5f086183f8884b2aa4e58c987466b6704`.
- Inherited Joint fare: Run `49505909515`, Artifact `16862301600`, result Commit `2c1f337fe16214cb7e478d12e501b6c360642a4c` (not retested).
- Patch: `build-support/f19h/F19H_speed_fallback.patch`, Commit `18a814913507353043a0bfcda369c30c4ad989d0`.
- Workflow: Commit `d8d69074c66ccc099e5dedaf6156c6203a9a1094`, Run `49605810475`, Job `152761296636`, conclusion success.
- Artifact `16912425469`, 160499 bytes, SHA-256 `7d7151d41e681b1b79e764ec264a08f783cfa75a33fc477d98485ea66a6f8ce5`.
- Verified AArch64 object 862200 bytes, SHA-256 `481580b936e93c1695dd500de419a8ba57b33d5430bf8e18e5133cf18069d7f8`.
- Changed geometry.cpp SHA-256 `69b32851f4dabb8899a453e2ddc95364a21228de3ed96f23de0204d9d7209e27`.
- Existing 261101 MWM read-only evidence: specified 70 km/h motorway yields 66.5/65.1 km/h internal weight/eta speeds. A raw-speed-absent trunk feature uses 103 km/h generic baseline and 92.7 km/h effective speed. This is an estimation inconsistency, not a claim that the legal speed is 92.7. Source fallback cap uses at most 60 km/h base estimate for unspecified ordinary-road or ramp speeds in Hokkaido; does not raise a slower original estimate, modify explicit speed attributes or assign any fare/free membership. Policy/algorithm, warning/UI, MWM/indices unchanged. Source reference for conservative general road bound: https://www.npa.go.jp/bureau/traffic/seikatsudouro/seikatsudoro.html (not a claim on individual signs/road speed).
- Independent new source-body fixture PASS (5 region assertions + 12 speed/guard cases). Actual changed translation unit ARM64 compilation PASS; no full product relink, APK or corrected runtime routing claimed.
- Original baseline isolated real-MWM diagnostic Run `49602385283`, Artifact `16910998981`, sha256 `c9d1af98c65b8a551f1455439151834364760f0fda013ba04bb1ee3d97981ec7`. Private detailed incident traces retained in private saved results, not published here.
- Remaining: actual corrected end-to-end route/ETA verification without artificial-waypoint distortion. Missing explicit motorway speeds remain unchanged; no unverified motorway limit applied statewide. Terminal IC choice not declared PASS. No pre-existing PASS retest, no map distributor retrieval, no index regeneration, no APK or paid runner.
