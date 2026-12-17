# F20 state and boundary audit
Baseline AST run 50118396465 artifact 17146232152. No engine modifications or tests.
## Confirmed source observations
- upstream libs/routing/base/astar_algorithm.hpp:300-344,625-670: bestDistance and parent keyed only by Vertex; ExistsStateWithBetterDistance compares Weight, then UpdateDistance/UpdateParent overwrite. Elapsed time is not a separate label key. Time-dependent dominance is not established.
- CB6 index_graph.cpp:300-389: invalid geometry, FeatureAllowed, direction and joint connectivity precede reverse conditional exclusion, access checks, U-turn/restriction checks and JointAllowed. Free observation is not exhaustive; freeSeen=0 does not prove absence of free roads.
- CB6 index_graph_starter.cpp:238-303: ConvertToReal failure accepted as synthetic by fare filter; mapped fake segment weight scales underlying real segment by length ratio. Need prove classification completeness and elapsed semantics for partial edges.
- CB6 world_graph.cpp:9-29: GetTwins invokes segment overload with zero RouteWeight and useAccessConditional=false. CB6 single_vehicle_world_graph.cpp:89-126: segment overload does not forward useAccessConditional to IndexGraph; joint path separately calls CheckAndProcessTransitFeatures. Need establish actual reachable boundary paths in strict Joints mode.
- CB6 index_router.cpp:698-719: final strict audit checks converted real segment fare and independentAudit before RedressRoute; no explicit final conditional access check in this block. ETA accumulation at 1719-1724 is separate. Full redress transitive audit pending.
## Decision
Whole-engine consistency NOT established. Do not modify engine. No route-specific causal conclusion. Remaining: actual official free keys through graph topology and every prefilter, joint boundary timing, fake mapping completeness, transitive final conditional validation and time-dependent dominance proof.
