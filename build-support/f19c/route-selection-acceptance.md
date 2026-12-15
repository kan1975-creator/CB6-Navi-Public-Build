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

## Mandatory simultaneous alternative display
- Generate three distinct actual route geometries where valid alternatives exist, not merely three mode buttons.
- Display all available alternatives simultaneously on the map with distinct colors, distance, ETA, toll status and applicable ICs before guidance.
- Select by tapping map route or list; start guidance with selected route and retain its policy on rerouting.
- Deduplicate identical directed paths; seek a valid alternative if recommended duplicates another route. Never fabricate or force unsafe detours; show fewer routes explicitly if three valid distinct alternatives cannot be obtained.
- Reuse computed candidates and bound additional search to protect low-spec CB6.
- UI implementation and product verification remain pending.
