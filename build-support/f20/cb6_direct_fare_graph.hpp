#pragma once
#include "cb6_direct_fare_joint.hpp"
#include "routing/segment.hpp"
#include "routing/routing_options.hpp"
namespace routing::cb6::direct_fare {
struct SegmentEvidence { Evidence fare; bool motorway; bool legal; };
using Lookup = SegmentEvidence (*)(Segment const &);
inline thread_local Lookup g_lookup = nullptr;
class ScopedLookup {
  Lookup m_previous;
public:
  explicit ScopedLookup(Lookup lookup):m_previous(g_lookup){g_lookup=lookup;}
  ~ScopedLookup(){g_lookup=m_previous;}
  ScopedLookup(ScopedLookup const&)=delete;
  ScopedLookup& operator=(ScopedLookup const&)=delete;
};
template<class Road>
bool FeatureAllowed(Road const & road, RoutingOptions options) {
  if (g_lookup) options.Remove(RoutingOptions::Toll);
  return road.SuitableForOptions(options);
}
inline bool SegmentAllowed(Segment const & s, RoutingOptions const & options) {
  if (!g_lookup) return true;
  auto const e=g_lookup(s);
  return Allows(e.fare,options.Has(RoutingOptions::Toll),
                options.Has(RoutingOptions::Motorway),e.motorway,e.legal);
}
inline bool JointAllowed(Segment const & first,uint32_t last,bool outgoing,RoutingOptions const & options) {
  if (!g_lookup) return true;
  return AllowsJoint(first,last,outgoing,options.Has(RoutingOptions::Toll),
                     options.Has(RoutingOptions::Motorway),g_lookup);
}
}
