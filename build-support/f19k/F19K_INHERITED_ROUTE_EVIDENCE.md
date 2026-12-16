# F19K source and workflow correction
F19J Run49630741670 host restored F19E index_router.cpp, SHA256 2e073000cda52dd4012084592e1c53d0907d7ce4d7e0ee8ee4d7c39735ceae88. Its Workflow applied the three F19H fare/speed patches, but not the separate F19H_partial.patch, F19H_additional.patch, F19H_pairs.patch. The source F19H IC candidate code therefore was absent. F19J candidate route 26.977km must NOT be interpreted as the fully patched F19H result.
F19K applies those existing exact patches in partial, additional, pairs order, resulting source SHA256 6e8b247ca7d4475d1e4c9eff9fd3548f17fcf60c0ca2cadf9ee099a7e51a88d4. Host-only, no new product speed or tariff changes. Source anchors applied locally; standalone telemetry formatter passed compiler format/sum test. Full host link/runtime pending until actual Actions and map diagnostic complete.
F19K final ETA captures original/corrected movement speed, movement time, traffic time, RoadPenalty type/time, base angular time, incremental opposing-traffic crossing time, U-turn, ferry, partial edge scale, residual, and MWM/feature/direction/ordinal. Candidate evaluation records actual validated paths after selection, with integrated score, rank, ETA, distance, and entry/exit directed member keys. These keys are not automatically IC names. Returned route name/IC ref output permits matching where present.
Fixed upstream road_penalty.hpp: car controlled junction 10s, uncontrolled junction 5s. road_penalty_generator.cpp maps traffic_signals AND railway crossing/level_crossing to controlled junction, stop/give_way/uncontrolled/marked crossing to uncontrolled junction. Native stored type alone does not distinguish signal from railway crossing.
Existing F19J maps/resources and diagnostic result remain in f19j and CB6_F19J_EXECUTION_CHECKPOINT.zip (not re-downloaded); no preceding PASS test repeated. New diagnostic call will reconstruct actual final path components, not repeat previous successful outcome verification.

## New read-only analysis of inherited actual route
The Sapporo MWM section table points to roadpenalty offset 75731552, section length 640869 bytes; four vehicle tables of 14241 entries. Decoded exact Car table (vehicle index 2) from already saved MWM without graph/index generation. RoadPoint is the previous real segment's front point; forward index+1, backward index. In inherited urban policy2 route, five stored controlled-junction entries align with positive final-path residual:
- Previous feature 922, point 5, next ordinal 9: 10 seconds, residual 10 seconds.
- Previous feature 922, point 8, next ordinal 12: 10 seconds, residual 10.033607415392 seconds.
- Previous feature 929, point 3, next ordinal 15: 10 seconds, residual 10.08769379734 seconds.
- Previous feature 4844, point 4, next ordinal 19: 10 seconds, residual 24.357457139091 seconds.
- Previous feature 43007, point 5, next ordinal 21: 10 seconds, residual 10 seconds.
Total 50 seconds of stored controlled-junction penalty; residual after stored nodes 29.7442250667 sec. No matching geometry U-turn in the urban path. Candidate non-keyed turn logs numerically corroborate 14.3575s crossing and 7.24032s non-crossing, but are not accepted as definitive final-route attribution. Controlled junction type includes signal/rail crossings, no distinction from type alone.
F19J's inherited West policy1 selected route repeated 87 physical motorway segments in opposite directions: first-pass distance 7699.2404154714m and reverse repeat distance 7699.2404154714m (15,398.4808309428m for both passes), 976.90499786498s in total. Policy2 selected route has zero such repetitions. F19J older IC candidate source chain omission is confirmed, so do not attribute this detour to F19H with all three IC patches applied. F19K must compare with restored candidate logic.

## Stored point records

```json
{
  "section_info": {
    "Japan_Hokkaido Region_Sapporo": {
      "offset": 75731552,
      "size": 640869,
      "vehicle_counts": [
        14241,
        14241,
        14241,
        14241,
        14241
      ]
    }
  },
  "records": [
    {
      "route": "primary",
      "ordinal": "3",
      "feature": "42837",
      "segment": "11",
      "forward": "1"
    },
    {
      "route": "primary",
      "ordinal": "4",
      "feature": "145030",
      "segment": "7",
      "forward": "1",
      "previous_feature": 42837,
      "previous_front_point": 12,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -5.768718835952313e-13,
      "after_node": -5.768718835952313e-13,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "5",
      "feature": "145030",
      "segment": "8",
      "forward": "1",
      "previous_feature": 145030,
      "previous_front_point": 8,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 9.340084261566517e-12,
      "after_node": 9.340084261566517e-12,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "6",
      "feature": "145030",
      "segment": "9",
      "forward": "1",
      "previous_feature": 145030,
      "previous_front_point": 9,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -1.2774892255151826e-11,
      "after_node": -1.2774892255151826e-11,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "7",
      "feature": "922",
      "segment": "3",
      "forward": "1",
      "previous_feature": 145030,
      "previous_front_point": 10,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 8.025146699072,
      "after_node": 8.025146699072,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "8",
      "feature": "922",
      "segment": "4",
      "forward": "1",
      "previous_feature": 922,
      "previous_front_point": 4,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -2.000177801164682e-12,
      "after_node": -2.000177801164682e-12,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "9",
      "feature": "922",
      "segment": "5",
      "forward": "1",
      "previous_feature": 922,
      "previous_front_point": 5,
      "stored_type": "controlled_junction",
      "stored_seconds": 10,
      "remaining_seconds": 9.999999999968,
      "after_node": -3.199929210495611e-11,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "10",
      "feature": "922",
      "segment": "6",
      "forward": "1",
      "previous_feature": 922,
      "previous_front_point": 6,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 1.999733711954832e-12,
      "after_node": 1.999733711954832e-12,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "11",
      "feature": "922",
      "segment": "7",
      "forward": "1",
      "previous_feature": 922,
      "previous_front_point": 7,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -4.000133557724439e-12,
      "after_node": -4.000133557724439e-12,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "12",
      "feature": "929",
      "segment": "0",
      "forward": "1",
      "previous_feature": 922,
      "previous_front_point": 8,
      "stored_type": "controlled_junction",
      "stored_seconds": 10,
      "remaining_seconds": 10.033607415392,
      "after_node": 0.03360741539199985,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "13",
      "feature": "929",
      "segment": "1",
      "forward": "1",
      "previous_feature": 929,
      "previous_front_point": 1,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -8.881784197001252e-16,
      "after_node": -8.881784197001252e-16,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "14",
      "feature": "929",
      "segment": "2",
      "forward": "1",
      "previous_feature": 929,
      "previous_front_point": 2,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -1.0600031963292622e-10,
      "after_node": -1.0600031963292622e-10,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "15",
      "feature": "4844",
      "segment": "0",
      "forward": "1",
      "previous_feature": 929,
      "previous_front_point": 3,
      "stored_type": "controlled_junction",
      "stored_seconds": 10,
      "remaining_seconds": 10.08769379734,
      "after_node": 0.08769379734000005,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "16",
      "feature": "4844",
      "segment": "1",
      "forward": "1",
      "previous_feature": 4844,
      "previous_front_point": 1,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 6.111022798904742e-11,
      "after_node": 6.111022798904742e-11,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "17",
      "feature": "4844",
      "segment": "2",
      "forward": "1",
      "previous_feature": 4844,
      "previous_front_point": 2,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -1.2422229911379645e-10,
      "after_node": -1.2422229911379645e-10,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "18",
      "feature": "4844",
      "segment": "3",
      "forward": "1",
      "previous_feature": 4844,
      "previous_front_point": 3,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 6.200001623213325e-11,
      "after_node": 6.200001623213325e-11,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "19",
      "feature": "43007",
      "segment": "3",
      "forward": "1",
      "previous_feature": 4844,
      "previous_front_point": 4,
      "stored_type": "controlled_junction",
      "stored_seconds": 10,
      "remaining_seconds": 24.357457139091,
      "after_node": 14.357457139091,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "20",
      "feature": "43007",
      "segment": "4",
      "forward": "1",
      "previous_feature": 43007,
      "previous_front_point": 4,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -5.714317907745681e-13,
      "after_node": -5.714317907745681e-13,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "21",
      "feature": "43007",
      "segment": "5",
      "forward": "1",
      "previous_feature": 43007,
      "previous_front_point": 5,
      "stored_type": "controlled_junction",
      "stored_seconds": 10,
      "remaining_seconds": 9.999999999985715,
      "after_node": -1.4285461702456814e-11,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "22",
      "feature": "43007",
      "segment": "6",
      "forward": "1",
      "previous_feature": 43007,
      "previous_front_point": 6,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": -7.141842672808707e-12,
      "after_node": -7.141842672808707e-12,
      "uturn_geometry": false,
      "same_feature": true
    },
    {
      "route": "primary",
      "ordinal": "23",
      "feature": "145099",
      "segment": "2",
      "forward": "0",
      "previous_feature": 43007,
      "previous_front_point": 7,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 7.240320015979424,
      "after_node": 7.240320015979424,
      "uturn_geometry": false,
      "same_feature": false
    },
    {
      "route": "primary",
      "ordinal": "24",
      "feature": "145099",
      "segment": "1",
      "forward": "0",
      "previous_feature": 145099,
      "previous_front_point": 2,
      "stored_type": "none",
      "stored_seconds": 0,
      "remaining_seconds": 4.175326751010289e-12,
      "after_node": 4.175326751010289e-12,
      "uturn_geometry": false,
      "same_feature": true
    }
  ]
}
```

## Exploration weight versus ETA (additional source/data cross-check)
Fixed CarModel off-road speed is 0.01 km/h for Weight and kNotUsed for ETA. EdgeEstimator::CalcOffroad returns zero for kNotUsed. F19J West policy1 and policy2 have the same difference between total geometry and reported real-interval length: 1131.011073m. If treated as pure off-road, this corresponds to ~407163.986s of search weight; the stored F09U BOTH weights are 408137 and 409171, consistent with a common large connection/snap weight rather than the route ETA. Do not interpret it as 113 hours of driving. The large off-road connection also limits representativeness of these test coordinates. No arbitrary change to the standard snap policy.

## Other regions' already-saved roadpenalty sections
East car table 2467 entries (2328 controlled, 136 gate, 3 uncontrolled); North 6076 (5766 controlled, 309 gate, 1 uncontrolled); West 4503 (4255 controlled, 248 gate). Read-only decode, each section format validated, no index regeneration. This confirms common stored encoding, not actual signal count or measured delay.

## Native diagnostic Run
Run 49679427601 / Job 153024415827; workflow commit 30cdfe6e333ea2048fc5d9a687918f6c21e0fdc5; Steps 1–6 PASS; Step7 native host compile in progress. No ARM64 or APK build launched.

## Compile continuation
Run49679427601 Job153024415827 Step1–6 PASS; Step7 reached 462/464, successfully linked librouting.a, including index_router.cpp.o, index_graph.cpp.o, index_graph_starter.cpp.o, edge_estimator.cpp.o, geometry.cpp.o. replay.cpp.o failed because new std::ofstream names conflicted with inherited std::set<std::string> names. The new stream alone was renamed routeNames; static conflict check passed; no product code or diagnostic component change. Workflow fix commit b7c5b43157da61517833cc3cdda3913ebb6bfff0; new Run49681296623 Job153031018153 started. Temporary hosted runner discarded compiled objects on failure; no prior runtime PASS tests rerun. 
ARM64 provenance: Run49498247177 previously compiled partial and additional F19H IC patches, not pairs; prior PASS scope preserved. F19H speed-final Workflow at 463211f4ac8d7dbecaad24429f9fbc6c48bdc7d6 did not apply IC chain; prior successful speed/geometry evidence remains valid but not proof of IC optimality with this chain. 
