#pragma once
#include "cb6_direct_fare_joint.hpp"
#include "routing/segment.hpp"
#include "routing/routing_options.hpp"
#include <functional>
#include <utility>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
namespace routing::cb6::direct_fare {
struct SegmentEvidence { Evidence fare; bool motorway; bool legal; };
using Lookup = std::function<SegmentEvidence(Segment const &)>;
inline thread_local Lookup g_lookup;
inline bool TraceCandidates() { static bool const enabled = std::getenv("CB6_F20_WEIGHT_TRACE") != nullptr; return enabled; }
struct CandidateTrace {
  uint64_t featureRejected=0, restricted=0, freeSeen=0, freeRejected=0, jointRejected=0;
  ~CandidateTrace() { if (TraceCandidates()) std::fprintf(stderr,"F20_CANDIDATES feature_rejected=%llu restricted=%llu free_seen=%llu free_rejected=%llu joint_rejected=%llu\n",(unsigned long long)featureRejected,(unsigned long long)restricted,(unsigned long long)freeSeen,(unsigned long long)freeRejected,(unsigned long long)jointRejected); }
};
inline thread_local CandidateTrace g_trace;
inline void TraceEvidence(char const * stage, Segment const & s, SegmentEvidence const & e, bool allowed) {
  if (!TraceCandidates()) return;
  auto const fare=Resolve(e.fare);
  if (fare==Fare::Free) { ++g_trace.freeSeen; if (!allowed) ++g_trace.freeRejected; }
  static thread_local unsigned logged=0;
  if ((fare==Fare::Free || !allowed) && logged<512) { ++logged; std::fprintf(stderr,"F20_CANDIDATE stage=%s mwm=%u feature=%u segment=%u forward=%d fare=%d motorway=%d legal=%d allowed=%d\n",stage,(unsigned)s.GetMwmId(),(unsigned)s.GetFeatureId(),(unsigned)s.GetSegmentIdx(),(int)s.IsForward(),(int)fare,(int)e.motorway,(int)e.legal,(int)allowed); }
}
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
  bool const allowed=road.SuitableForOptions(options);
  if (!allowed && TraceCandidates()) ++g_trace.featureRejected;
  return allowed;
}
inline bool StrictAllowed(Segment const & s) {
  if (!g_lookup) return true;
  auto const e=g_lookup(s);
  return Allows(e.fare,true,false,e.motorway,e.legal);
}
inline bool SegmentAllowed(Segment const & s, RoutingOptions const & options) {
  if (!g_lookup || !options.Has(RoutingOptions::Toll)) return true;
  auto const e=g_lookup(s);
  bool const allowed=Allows(e.fare,true,options.Has(RoutingOptions::Motorway),e.motorway,e.legal);
  TraceEvidence("segment",s,e,allowed);
  return allowed;
}
inline bool JointAllowed(Segment const & first,uint32_t last,bool outgoing,RoutingOptions const & options) {
  if (!g_lookup || !options.Has(RoutingOptions::Toll)) return true;
  bool const avoidMotorway=options.Has(RoutingOptions::Motorway);
  bool const allowed=AllowsJoint(first,last,outgoing,true,avoidMotorway,[&](Segment const & s) {
    auto const e=g_lookup(s);
    TraceEvidence("joint",s,e,Allows(e.fare,true,avoidMotorway,e.motorway,e.legal));
    return e;
  });
  if (!allowed && TraceCandidates()) ++g_trace.jointRejected;
  return allowed;
}
}
