#pragma once
#include "cb6_direct_fare_joint.hpp"
#include "routing/segment.hpp"
#include "routing/routing_options.hpp"
#include <functional>
#include <utility>
namespace routing::cb6::direct_fare {
struct SegmentEvidence { Evidence fare; bool motorway; bool legal; };
using Lookup = std::function<SegmentEvidence(Segment const &)>;
inline thread_local Lookup g_lookup;
class ScopedLookup {
  Lookup m_previous;
public:
  explicit ScopedLookup(Lookup lookup):m_previous(std::move(g_lookup)){g_lookup=std::move(lookup);}
  ~ScopedLookup(){g_lookup=std::move(m_previous);}
  ScopedLookup(ScopedLookup const&)=delete;
  ScopedLookup& operator=(ScopedLookup const&)=delete;
};
template<class Road>
bool FeatureAllowed(Road const & road, RoutingOptions options) {
  if (g_lookup) options.Remove(RoutingOptions::Toll);
  return road.SuitableForOptions(options);
}
inline bool StrictAllowed(Segment const & s) {
  if (!g_lookup) return true;
  auto const e=g_lookup(s);
  return Allows(e.fare,true,false,e.motorway,e.legal);
}
inline bool SegmentAllowed(Segment const & s, RoutingOptions const & options) {
  if (!g_lookup || !options.Has(RoutingOptions::Toll)) return true;
  auto const e=g_lookup(s);
  return Allows(e.fare,true,options.Has(RoutingOptions::Motorway),e.motorway,e.legal);
}
inline bool JointAllowed(Segment const & first,uint32_t last,bool outgoing,RoutingOptions const & options) {
  if (!g_lookup || !options.Has(RoutingOptions::Toll)) return true;
  return AllowsJoint(first,last,outgoing,true,options.Has(RoutingOptions::Motorway),g_lookup);
}
}
