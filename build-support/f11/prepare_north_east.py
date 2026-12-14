"""F11 North/East-only host test harness.
Restore production source from Artifact 16746822203 unchanged.
Only temporary host-test instrumentation and test-map acceptance are modified.
"""
from pathlib import Path
import re
root=Path("comaps/libs/routing")
def one(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b,1)
p=root/"index_graph_loader.cpp"
s=p.read_text()
assert s.count("if (eligible) graph->SetCb6FareRegion(region);")==1
g=(root/"index_graph.cpp").read_text()
assert g.count("bool cb6PaidJoint = false;")==1
assert g.count("cb6::F10Contains(cb6::kF10Paid, candidate, m_cb6FareRegion)")==1
assert g.count("cb6::F10Contains(cb6::kF10Paid, to, m_cb6FareRegion)")==1
anchor="cb6::F10Contains(cb6::kF10Paid, segment, m_cb6FareRegion)"
assert g.count(anchor)==1
before=g[:g.index(anchor)]
sig=list(re.finditer(r"bool\s+IndexGraph::(\w+)\s*\(([^{}]*)\)\s*const\s*\{",before))[-1]
method,params=sig.groups()
args=[]
for param in params.split(","):
    if "RoadGeometry" in param: args.append("road")
    elif re.search(r"\bSegment\b",param): args.append("segment")
    else: raise RuntimeError("Unrecognized policy signature: "+params)
assert "segment" in args
h=root/"index_graph.hpp"
hs=h.read_text()
i=hs.index("\nprivate:")
hook="""
#if defined(CB6_F06Y_ISOLATED_ROUTE_TEST)
  bool Cb6F11Policy(Segment const & segment) const
  {
    auto const & road=GetRoadGeometry(segment.GetFeatureId());
    if (!road.IsValid()) throw std::runtime_error("F11 invalid key geometry");
    return %s(%s);
  }
  bool Cb6F11Native(Segment const & segment) const
  {
    return GetRoadGeometry(segment.GetFeatureId()).SuitableForOptions(m_avoidRoutingOptions);
  }
  bool Cb6F11JointCandidate(Segment const & segment) const
  {
    SegmentListT children;
    GetSegmentCandidateForRoadPoint(RoadPoint(segment.GetFeatureId(),segment.GetPointId(false)),
                                    segment.GetMwmId(),true,children);
    for (auto const & child:children) if(child==segment) return true;
    return false;
  }
#endif
"""%(method,", ".join(args))
h.write_text("#include <stdexcept>\n"+hs[:i]+hook+hs[i:])
loader_audit=r"""
#if defined(CB6_F06Y_ISOLATED_ROUTE_TEST)
    if (eligible && m_avoidRoutingOptions.Has(RoutingOptions::Option::Toll))
    {
      unsigned paid=0, free=0;
      for (auto const & k: cb6::kF10Paid)
      {
        if (k.region != region) continue;
        Segment const seg(numMwmId,k.feature,k.segment,k.forward);
        graph->SetCb6OfficialFreeEnabled(false);
        bool const offPolicy=graph->Cb6F11Policy(seg);
        bool const offJoint=graph->Cb6F11JointCandidate(seg);
        bool const off=offPolicy || offJoint;
        graph->SetCb6OfficialFreeEnabled(true);
        bool const onPolicy=graph->Cb6F11Policy(seg);
        bool const onJoint=graph->Cb6F11JointCandidate(seg);
        bool const on=onPolicy || onJoint;
        if (off || on)
        {
          std::cout<<"F11 PAID FAIL offPolicy "<<offPolicy<<" offJoint "<<offJoint<<" onPolicy "<<onPolicy<<" onJoint "<<onJoint<<std::endl;
          throw std::runtime_error("F11 paid candidate escaped: "+region+" "+std::to_string(k.feature)+" "+std::to_string(k.segment));
        }
        ++paid;
      }
      for (auto const & k: cb6::kF10Free)
      {
        if (k.region != region) continue;
        Segment const seg(numMwmId,k.feature,k.segment,k.forward);
        graph->SetCb6OfficialFreeEnabled(false);
        bool const off=graph->Cb6F11Policy(seg);
        bool const native=graph->Cb6F11Native(seg);
        graph->SetCb6OfficialFreeEnabled(true);
        bool const on=graph->Cb6F11Policy(seg);
        if (off != native || (native && !on))
          throw std::runtime_error("F11 free switch changed native restrictions: "+region+" "+std::to_string(k.feature));
        if (!on)
          throw std::runtime_error("F11 certified free key not supplied: "+region+" "+std::to_string(k.feature));
        ++free;
      }
      graph->SetCb6OfficialFreeEnabled(m_cb6OfficialFreeEnabled);
      std::cout<<"F11 GRAPH "<<region<<" free "<<free<<" paid "<<paid<<" PASS"<<std::endl;
    }
#endif
"""
s=one(s,"    DeserializeIndexGraph(*value, m_vehicleType, *graph);","    DeserializeIndexGraph(*value, m_vehicleType, *graph);\n"+loader_audit)
p.write_text('#include "routing/cb6_f10_fare.hpp"\n#include <iostream>\n#include <stdexcept>\n'+s)
# Actual failure: old test harness rejects North/East immediately after map registration.
# Retain all test cases/guards, replacing only the allowed pair and two-region exit condition.
src=Path("deliver/F11_real_mwm.cpp").read_text()
src=one(src,'if(names != std::set<std::string>{"Japan_Hokkaido Region_Sapporo","Japan_Hokkaido Region_West"}) return 5;',
            'if(names != std::set<std::string>{"Japan_Hokkaido Region_East","Japan_Hokkaido Region_North"}) return 5;')
src=one(src,'return success && names.size()==4 ? 0 : 8;', 'return success && names.size()==2 ? 0 : 8;')
Path("F11_north_east_mwm.cpp").write_text(src)
Path("deliver/F11_north_east_mwm.cpp").write_text(src)
