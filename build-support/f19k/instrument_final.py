#!/usr/bin/env python3
"""F19K host-only instrumentation; fail closed on source drift."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/'libs/routing'
def rep(s,a,b):
    if s.count(a)!=1: raise RuntimeError(f"expected one anchor, found {s.count(a)}: {a[:200]}")
    return s.replace(a,b,1)
def edit(n,fn):
    p=root/n
    p.write_text(fn(p.read_text()))
header=r'''#pragma once
#include <cstdio>
#include <cstddef>
namespace routing::f19k {
struct Step {
  double base=0, traffic=0, scale=1, node=0, turn=0, crossing=0, uturn=0, ferry=0, angle=0, coef=0;
  double weightSpeed=0, etaSpeed=0, originalWeight=0, originalEta=0;
  int highway=-1, city=-1, explicitSpeed=-1, defaultSpeed=-1, nodeType=-1, crosses=-1, leftHand=-1, trafficGroup=-1;
  unsigned movements=0, nodes=0, turns=0;
};
inline thread_local Step * current=nullptr;
inline thread_local unsigned traceCounter=0;
struct Capture {
  Step * previous;
  explicit Capture(Step & s):previous(current){current=&s;}
  ~Capture(){current=previous;}
  Capture(Capture const &)=delete;
};
template <class S> void Key(char const * label, S const & s) {
  std::fprintf(stderr," %s=%u:%u:%u:%d",label,unsigned(s.GetMwmId()),unsigned(s.GetFeatureId()),
               unsigned(s.GetSegmentIdx()),int(s.IsForward()));
}
template <class S> void Print(unsigned trace,int policy,std::size_t ordinal,S const & from,S const & raw,S const & real,
  bool realValid,Step const & s,double seconds)
{
  double const base=s.base*s.scale, traffic=s.traffic*s.scale;
  double const rest=seconds-base-traffic-s.node-s.turn-s.crossing-s.uturn-s.ferry;
  std::fprintf(stderr,"F19K_ETA trace=%u policy=%d ordinal=%zu",trace,policy,ordinal);
  Key("from",from); Key("raw",raw); Key("real",real);
  std::fprintf(stderr,
    " real_valid=%d total=%.12g movement=%.12g traffic=%.12g scale=%.12g node_type=%d node=%.12g"
    " turn=%.12g crossing=%.12g uturn=%.12g ferry=%.12g angle=%.12g coefficient=%.12g crosses=%d left_hand=%d"
    " remaining=%.12g movement_calls=%u node_calls=%u turn_calls=%u highway=%d city=%d explicit=%d default=%d"
    " weight_speed=%.12g eta_speed=%.12g original_weight=%.12g original_eta=%.12g traffic_group=%d\n",
    int(realValid),seconds,base,traffic,s.scale,s.nodeType,s.node,s.turn,s.crossing,s.uturn,s.ferry,
    s.angle,s.coef,s.crosses,s.leftHand,rest,s.movements,s.nodes,s.turns,s.highway,s.city,s.explicitSpeed,s.defaultSpeed,
    s.weightSpeed,s.etaSpeed,s.originalWeight,s.originalEta,s.trafficGroup);
}
} // namespace routing::f19k
'''
(root/'f19k_trace.hpp').write_text(header)
def inc(s): return '#include "routing/f19k_trace.hpp"\n'+s
def geom_h(s):
    s=rep(s,'  SpeedKMpH const & GetSpeed(bool forward) const;', '''  SpeedKMpH const & GetSpeed(bool forward) const;
  SpeedKMpH const & GetF19KOriginalSpeed(bool forward) const { return forward ? m_f19kForward : m_f19kBackward; }
  int GetF19KExplicitSpeed() const { return m_f19kExplicit; }
  int GetF19KDefaultSpeed() const { return m_f19kDefault; }''')
    return rep(s,'  SpeedKMpH m_forwardSpeed;', '''  SpeedKMpH m_f19kForward;
  SpeedKMpH m_f19kBackward;
  int m_f19kExplicit = -1, m_f19kDefault = -1;
  SpeedKMpH m_forwardSpeed;''')
edit('geometry.hpp',geom_h)
def geom(s):
    a='  auto const & optionsClassfier = RoutingOptionsClassifier::Instance();'
    return rep(s,a,'''  // Diagnostic copy records the standard model results without changing the adopted speed.
  m_f19kExplicit = int(params.m_maxspeed.IsValid());
  m_f19kDefault = int(params.m_defSpeedKmPH);
  params.m_forward = true;
  m_f19kForward = vehicleModel.GetSpeed(types, params);
  params.m_forward = false;
  m_f19kBackward = vehicleModel.GetSpeed(types, params);
'''+a)
edit('geometry.cpp',geom)
def estimator(s):
    s=inc(s)
    a='  double result = road.GetDistance(segment.GetSegmentIdx()) / GetSpeedMpS(purpose, segment, road);'
    s=rep(s,a,a+'''
  auto * d = purpose == Purpose::ETA ? f19k::current : nullptr;
  if (d)
  {
    ++d->movements;
    d->base += result;
    d->highway = road.GetHighwayType() ? int(*road.GetHighwayType()) : -1;
    d->city = int(road.IsInCity());
    d->explicitSpeed = road.GetF19KExplicitSpeed();
    d->defaultSpeed = road.GetF19KDefaultSpeed();
    auto const & speed = road.GetSpeed(segment.IsForward());
    auto const & original = road.GetF19KOriginalSpeed(segment.IsForward());
    d->weightSpeed = speed.m_weight; d->etaSpeed = speed.m_eta;
    d->originalWeight = original.m_weight; d->originalEta = original.m_eta;
  }
  double const f19kBase = result;''')
    a='    SpeedGroup const speedGroup = m_trafficStash->GetSpeedGroup(segment);'
    s=rep(s,a,a+'\n    if (d) d->trafficGroup = int(speedGroup);')
    a='  return result;\n}\n\n// EdgeEstimator -----------------------------------------------------------------------------------'
    s=rep(s,a,'  if (d) d->traffic += result - f19kBase;\n'+a)
    i=s.index('double CarEstimator::GetTurnPenalty(')
    a='  auto const result = fabs(angle) * penalty * extra_penalty;'
    s=s[:i]+rep(s[i:],a,a+'''
  if (purpose == Purpose::ETA && f19k::current)
  {
    auto & d = *f19k::current;
    ++d.turns;
    double const base = fabs(angle) * penalty;
    d.turn += base; d.crossing += result - base;
    d.angle = angle; d.coef = penalty; d.crosses = int(turn_crosses_traffic);
    d.leftHand = int(is_left_hand_traffic);
  }''')
    return s
edit('edge_estimator.cpp',estimator)
def graph(s):
    s=inc(s)
    a='  if (penalty)\n    penaltyTime = penalty->m_timeSeconds;'
    s=rep(s,a,a+'''
  auto * d = purpose == EdgeEstimator::Purpose::ETA ? f19k::current : nullptr;
  if (d) { ++d->nodes; d->node += penaltyTime; d->nodeType = penalty ? int(penalty->m_type) : 0; }''')
    a='''  if (IsUTurn(u, v))
    weightPenalty += m_estimator->GetUTurnPenalty(purpose);

  if (IsBoarding(fromPenaltyData.m_isFerry, toPenaltyData.m_isFerry))
    weightPenalty += m_estimator->GetFerryLandingPenalty(purpose);'''
    s=rep(s,a,'''  if (IsUTurn(u, v))
  {
    auto const seconds = m_estimator->GetUTurnPenalty(purpose);
    weightPenalty += seconds;
    if (d) d->uturn += seconds;
  }
  if (IsBoarding(fromPenaltyData.m_isFerry, toPenaltyData.m_isFerry))
  {
    auto const seconds = m_estimator->GetFerryLandingPenalty(purpose);
    weightPenalty += seconds;
    if (d) d->ferry += seconds;
  }''')
    return s
edit('index_graph.cpp',graph)
def starter(s):
    s=inc(s)
    a='    if (fullLen == 0.0)\n      return 0.0 * weight;'
    return rep(s,a,'''    if (purpose == EdgeEstimator::Purpose::ETA && f19k::current)
      f19k::current->scale = fullLen == 0.0 ? 0.0 : partLen / fullLen;
'''+a)
edit('index_graph_starter.cpp',starter)
def router(s):
    s=inc(s)
    # Capture the actual call once; no recomputation of final-path seconds.
    a='''  // Time at first route point - weight of first segment.
  double time = starter.CalculateETAWithoutPenalty(segments.front());
  times.emplace_back(time);

  for (size_t i = 1; i < segments.size(); ++i)
  {
    time += starter.CalculateETA(segments[i - 1], segments[i]);
    times.emplace_back(time);
  }'''
    s=rep(s,a,'''  // F19K: exactly the native ETA calls in RedressRoute, including partial/fake edges.
  unsigned const trace = ++f19k::traceCounter;
  auto evaluate = [&](size_t i) {
    f19k::Step details;
    double delta;
    {
      f19k::Capture capture(details);
      delta = i == 0 ? starter.CalculateETAWithoutPenalty(segments.front())
                     : starter.CalculateETA(segments[i - 1], segments[i]);
    }
    auto real = segments[i];
    bool const valid = starter.ConvertToReal(real) && real.IsRealSegment();
    f19k::Print(trace, route.GetCb6Policy(), i+1, i == 0 ? segments[i] : segments[i-1],
                segments[i], real, valid, details, delta);
    return delta;
  };
  double time = evaluate(0);
  times.emplace_back(time);
  for (size_t i=1; i<segments.size(); ++i)
  {
    time += evaluate(i);
    times.emplace_back(time);
  }''')
    # Collect validated, certified candidates, not seed/candidate edge noise.
    a='    auto const emit = [&](RoutingResult<Vertex, Weight> && candidate)'
    s=rep(s,a,'''    struct F19KCandidate {
      std::vector<Segment> path;
      double weight, integrated, rank;
      std::size_t id;
    };
    std::vector<F19KCandidate> f19kCandidates;
    std::size_t f19kCount=0;
'''+a)
    a='      if (!toll && !certified && (!fallbackAvailable || candidate.m_distance < fallback.m_distance))'
    s=rep(s,a,'''      if (certified && !toll)
      {
        ++f19kCount;
        if (f19kCandidates.size() < 64)
          f19kCandidates.push_back({candidate.m_path, candidate.m_distance.GetWeight(),
            candidate.m_distance.GetIntegratedWeight(), rank(candidate), f19kCount});
      }
'''+a)
    # Pair attempt record, even if a leg fails; no changes to candidate eligibility.
    a='        ++pairAttempts;\n        RoutingResult<Vertex, Weight> joined, middle, tail;'
    s=rep(s,a,'''        ++pairAttempts;
        std::fprintf(stderr,"F19K_PAIR attempt=%zu",pairAttempts);
        f19k::Key("entry",entry.second); f19k::Key("exit",exit.second); std::fprintf(stderr,"\\n");
        RoutingResult<Vertex, Weight> joined, middle, tail;''')
    a='    if (m_cb6CaptureAlternatives && result == RouterResultCode::NoError)\n      for (size_t i = 0; i < retainedCertified.size(); ++i)'
    s=rep(s,a,'''    // Back-to-back native ETA evaluation occurs AFTER search/selection, not inside its deadline.
    for (auto const & record : f19kCandidates)
    {
      if (record.path.empty()) continue;
      double eta=starter.CalculateETAWithoutPenalty(record.path.front()), metres=0;
      for (size_t i=0; i<record.path.size(); ++i)
      {
        if (i>0) eta += starter.CalculateETA(record.path[i-1],record.path[i]);
        metres += ms::DistanceOnEarth(starter.GetRouteJunction(record.path,i).GetLatLon(),
                                     starter.GetRouteJunction(record.path,i+1).GetLatLon());
      }
      std::fprintf(stderr,"F19K_CANDIDATE id=%zu chosen=%d weight=%.12g integrated=%.12g rank=%.12g eta=%.12g metres=%.12g path=%zu",
        record.id,int(record.path==routingResult.m_path),record.weight,record.integrated,record.rank,eta,metres,record.path.size());
      bool in=false;
      for (size_t i=0; i<record.path.size(); ++i)
      {
        auto seg=record.path[i];
        bool const certifiedHere=starter.ConvertToReal(seg) && member(seg);
        if (certifiedHere && !in) f19k::Key("entry",seg);
        if (!certifiedHere && in) { auto prev=record.path[i-1]; starter.ConvertToReal(prev); f19k::Key("exit",prev); }
        if (certifiedHere && i+1==record.path.size()) f19k::Key("exit",seg);
        in=certifiedHere;
      }
      std::fprintf(stderr,"\\n");
    }
    std::fprintf(stderr,"F19K_CANDIDATE_COUNT validated=%zu recorded=%zu\\n",f19kCount,f19kCandidates.size());
'''+a)
    return s
edit('index_router.cpp',router)
print('F19K instrumentation anchors applied.')
