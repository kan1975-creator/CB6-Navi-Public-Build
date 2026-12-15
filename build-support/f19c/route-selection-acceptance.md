# CB6 route selection acceptance requirements

Required before product APK completion:
- Route search result screen offers Recommended, Certified free motorway priority, and General roads priority.
- Recommended compares valid candidates by native route weight; no forced free motorway selection.
- Free motorway priority uses certified free sections and automatically chooses entry/exit IC; no paid sections. If unavailable, explicitly indicate unavailable rather than mislabel fallback.
- General roads priority avoids motorways.
- Show distance, ETA and applicable ICs for available candidates; reuse generated candidates where safe to reduce CPU and memory.
- Preserve selected policy on rerouting; clear temporary selection when guidance ends.
- Existing settings and CoMaps engine preserved.
- Verify product UI, native policy wiring, cancellation, rerouting and direction-specific safety before APK completion. Existing PASS tests are inherited, not repeated.
- No paid Actions, map reacquisition, index regeneration or APK generation in current F19C stage.

Status: requirements recorded; product UI implementation and verification not yet established. F19C run 49454711036 remains the active native optimization run.
