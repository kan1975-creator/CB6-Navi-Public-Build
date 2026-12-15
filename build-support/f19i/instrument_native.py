#!/usr/bin/env python3
"""Instrument F19H restored sources for diagnostic builds only."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(s,a,b):
    if s.count(a)!=1: raise RuntimeError("expected unique anchor: "+a)
    return s.replace(a,b,1)
g=root/"libs/routing/geometry.cpp"
e=root/"libs/routing/edge_estimator.cpp"
s=g.read_text()
s=replace(s,'#include <algorithm>','#include <algorithm>\n#include <cstdio>')
anchor='  auto const & optionsClassfier = RoutingOptionsClassifier::Instance();'
s=replace(s,anchor,'''#ifdef CB6_F19I_DIAGNOSTIC
  for (bool forward : {true, false})
  {
    params.m_forward = forward;
    auto const original = vehicleModel.GetSpeed(types, params);
    auto const & corrected = forward ? m_forwardSpeed : m_backwardSpeed;
    std::fprintf(stderr, "F19I_SPEED feature=%u direction=%d highway=%d city=%d explicit=%d default=%g motorway_cap=%g original_weight=%g original_eta=%g corrected_weight=%g corrected_eta=%g\\n",
      fID, int(forward), m_highwayType ? int(*m_highwayType) : -1, int(m_inCity),
      int(params.m_maxspeed.IsValid()), double(params.m_defSpeedKmPH), double(motorwayCap),
      original.m_weight, original.m_eta, corrected.m_weight, corrected.m_eta);
  }
#endif
'''+anchor)
t=e.read_text()
t=replace(t,'#include "routing/edge_estimator.hpp"','#include "routing/edge_estimator.hpp"\n#include <cstdio>')
a='  double result = road.GetDistance(segment.GetSegmentIdx()) / GetSpeedMpS(purpose, segment, road);'
t=replace(t,a,a+'''
#ifdef CB6_F19I_DIAGNOSTIC
  double const baseSeconds = result;
#endif''')
a='  return result;\n}\n\n// EdgeEstimator -----------------------------------------------------------------------------------'
t=replace(t,a,'''#ifdef CB6_F19I_DIAGNOSTIC
  std::fprintf(stderr, "F19I_EDGE mwm=%u feature=%u segment=%u direction=%d purpose=%d base=%g traffic_adjusted=%g\\n",
    unsigned(segment.GetMwmId()), unsigned(segment.GetFeatureId()), unsigned(segment.GetSegmentIdx()),
    int(segment.IsForward()), int(purpose), baseSeconds, result);
#endif
'''+a)
a='  auto const result = fabs(angle) * penalty * extra_penalty;'
# identical expression exists in bicycle and car; isolate car function
i=t.index('double CarEstimator::GetTurnPenalty(')
t=t[:i]+replace(t[i:],a,a+'''
#ifdef CB6_F19I_DIAGNOSTIC
  std::fprintf(stderr, "F19I_TURN purpose=%d angle=%g coefficient=%g crossing=%d seconds=%g\\n",
    int(purpose), angle, penalty, int(turn_crosses_traffic), result);
#endif''')
a='  return 2 * 60;  // seconds'
t=replace(t,a,'''#ifdef CB6_F19I_DIAGNOSTIC
  std::fprintf(stderr, "F19I_UTURN seconds=120\\n");
#endif
'''+a)
g.write_text(s)
e.write_text(t)
