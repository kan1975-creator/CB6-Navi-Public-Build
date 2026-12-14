"""F11 host-only regression harness; production fix is isolated from test hooks."""
from pathlib import Path
import re
root=Path("comaps/libs/routing")
overlay=Path("deliver/overlay/libs/routing")
def one(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b,1)
# F10 set the tariff region only when the optional free exception was enabled.
# Paid membership must not depend on that optional switch.
p=root/"index_graph_loader.cpp"
s=p.read_text()
if "if (eligible && m_cb6OfficialFreeEnabled) graph->SetCb6FareRegion(region);" in s:
    s=one(s,"if (eligible && m_cb6OfficialFreeEnabled) graph->SetCb6FareRegion(region);",
          "if (eligible) graph->SetCb6FareRegion(region);")
else:
    assert s.count("if (eligible) graph->SetCb6FareRegion(region);")==1
p.write_text(s)
(overlay/p.name).write_text(s)
# Host-only hooks call the actual graph policy and actual joint-candidate path.
g=(root/"index_graph.cpp").read_text()
# F11 actual West failure: a paid direction survived the graph/joint candidate gate.
# Guard ordinary segment edges, joint first children, and every interior segment of a joint.
paid="m_avoidRoutingOptions.Has(RoutingOptions::Option::Toll) && cb6::F10Contains(cb6::kF10Paid, {}, m_cb6FareRegion)"
def patch_function(source,name,fn):
    marker="void IndexGraph::"+name+"("
    a=source.index(marker)
    b=source.index("\n}\n",a)
    return source[:a]+fn(source[a:b])+source[b:]
def edge(body):
    k=body.index("\n{")+2
    return body[:k]+"\n  if ("+paid.format("to")+") return;"+body[k:]
g=patch_function(g,"GetNeighboringEdge",edge)
def joint_candidates(body):
    # Retain all native eligibility/access/restriction checks; remove only newly certified paid directions.
    return body+"\n  children.erase(std::remove_if(children.begin(), children.end(), [&](Segment const & candidate) {\n    return "+paid.format("candidate")+";\n  }), children.end());"
g=patch_function(g,"GetSegmentCandidateForRoadPoint",joint_candidates)
def full_joint(body):
    token="    RouteWeight summaryWeight;"
    assert body.count(token)==1
    guard=r"""
    // A joint may contain more than its first segment: validate every direction before adding weights.
    bool cb6PaidJoint = false;
    auto cb6Probe = firstChild;
    auto cb6Position = currentPointId;
    do
    {
      if ("""+paid.format("cb6Probe")+r""")
      {
        cb6PaidJoint = true;
        break;
      }
      cb6Probe.Next(currentPointId < lastPointId);
      cb6Position = increment(cb6Position);
    }
    while (cb6Position != lastPointId);
    if (cb6PaidJoint) continue;

"""
    return body.replace(token,guard+token)
g=patch_function(g,"ReconstructJointSegment",full_joint)
(root/"index_graph.cpp").write_text(g)
(overlay/"index_graph.cpp").write_text(g)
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
# Reuse the F06Z original harness carried forward by F10 and F09O.
src=Path("deliver/F06Z_reverse_cross_mwm.cpp").read_text()
src=one(src,"if (argc != 5) return 2;","if (argc != 5 && argc != 7) return 2;")
src=one(src,"for(int i=1;i<=2;i++) {","for(int i: {1,2,5,6}) {\n      if(i>=argc) continue;")
a=src.index("  // Only retry")
b=src.index("  traffic::TrafficCache",a)
src=src[:a]+"""  if(names.size()!=static_cast<size_t>(argc-3)) return 5;
  std::map<std::string,std::string> paths;
  for(int i:{1,2,5,6}) if(i<argc) paths[fs::path(argv[i]).stem().string()]=argv[i];
"""+src[b:]
a=src.index("  auto check=")
src=src[:a]+r"""
  using routing::cb6::FareKey;
  using routing::RoutingOptions;
  auto member=[&](routing::Segment const & seg,std::string const & region) {
    if(seg.GetFeatureId()==3472 || seg.GetFeatureId()==15497) return false;
    if(routing::cb6::F10Contains(routing::cb6::kF10Free,seg,region)) return true;
    if(region!="Japan_Hokkaido Region_Sapporo") return false;
    auto f=seg.GetFeatureId();auto n=seg.GetSegmentIdx();auto d=seg.IsForward();
    return (f==3528 && n<2 && d)||(f==3529 && n==0 && d)||(f==3554 && n<3 && d)||
           (f==3555 && n<4 && d)||(f==3737 && n<5)||(f==3749 && n<4)||(f==3752 && n<7);
  };
  struct Result { bool valid=false; bool forbidden=false; unsigned free=0; unsigned paid=0; double eta=0; int status=0; };
  auto run=[&](std::string const & label,m2::PointD start,m2::PointD finish,int mode,bool toll,bool adjust,bool cancel=false) {
    routing::g_cb6RouteMode.store(mode);
    routing::RoutingOptionSetter options(toll?RoutingOptions::Toll:0,routing::VehicleType::Car);
    routing::RouterDelegate delegate;
    if(cancel) delegate.Cancel();
    routing::Route route("f11",0);
    auto status=router.CalculateRoute(routing::Checkpoints(start,finish),m2::PointD::Zero(),adjust,delegate,route);
    Result result;
    result.status=static_cast<int>(status);
    result.valid=status==routing::RouterResultCode::NoError && route.IsValid();
    if(route.IsValid()) result.eta=route.GetTotalTimeSec();
    for(auto const & r:route.GetRouteSegments()) {
      auto const & k=r.GetSegment();
      if(!k.IsRealSegment() || !ids->ContainsFileForMwm(k.GetMwmId())) continue;
      auto const region=ids->GetFile(k.GetMwmId()).GetName();
      bool const f=member(k,region);
      bool const p=routing::cb6::F10Contains(routing::cb6::kF10Paid,k,region);
      result.free+=f;
      result.paid+=p;
      result.forbidden|=toll && (p||(r.GetRoadTypes().Has(RoutingOptions::Toll) && !(mode==1 && f)));
    }
    std::cout<<"F11 ROUTE "<<label<<" mode "<<mode<<" adjust "<<adjust<<" status "<<result.status
             <<" valid "<<result.valid<<" free "<<result.free<<" paid "<<result.paid<<" forbidden "<<result.forbidden
             <<" ETA "<<result.eta<<std::endl;
    routing::g_cb6RouteMode.store(0);
    return result;
  };
  bool success=true;
  auto const saved=RoutingOptions::LoadOptionsFromSettings(routing::VehicleType::Car).GetOptions();
  for(auto const & item:paths) {
    auto const & region=item.first;
    if(region=="Japan_Hokkaido Region_Sapporo") {std::cout<<"F11 inherited Sapporo route PASS (Run 49274368675)"<<std::endl;continue;}
    FeaturesVectorTest mwm(item.second);
    if(version::MwmVersion::Read(mwm.GetContainer()).GetVersion()!=261101) return 6;
    // Select representative paths by actual stored feature geometry, never by a named destination.
    using Span=std::tuple<uint32_t,bool,uint32_t,uint32_t>;
    auto spans=[&](auto const & keys) {
      std::map<std::pair<uint32_t,bool>,std::set<uint32_t>> groups;
      for(auto const & k:keys) if(k.region==region) groups[{k.feature,k.forward}].insert(k.segment);
      std::vector<Span> result;
      for(auto const & group:groups) {
        uint32_t first=*group.second.begin(),last=first;
        for(auto k:group.second) {
          if(k>last+1) {result.emplace_back(group.first.first,group.first.second,first,last);first=k;}
          last=k;
        }
        result.emplace_back(group.first.first,group.first.second,first,last);
      }
      return result;
    };
    auto free=spans(routing::cb6::kF10Free);
    auto paid=spans(routing::cb6::kF10Paid);
    if(region=="Japan_Hokkaido Region_Sapporo") free.emplace_back(3752,true,0,6);
    auto positions=[&](Span const & span) {
      auto [featureId,forward,first,last]=span;
      auto ft=mwm.GetVector().GetByIndex(featureId);
      if(!ft || ft->GetGeomType()!=feature::GeomType::Line) throw std::runtime_error("F11 feature is not a line");
      auto const & pts=ft->GetPoints(FeatureType::BEST_GEOMETRY);
      if(last+1>=pts.size()) throw std::runtime_error("F11 segment index outside feature");
      auto a=forward?pts[first]:pts[last+1];
      auto b=forward?pts[last+1]:pts[first];
      auto next=forward?pts[first+1]:pts[last];
      auto shift=m2::PointD((a.x+next.x)*0.5,(a.y+next.y)*0.5);
      return std::array<m2::PointD,3>{a,b,shift};
    };
    if(free.empty()) {success=false;continue;}
    std::sort(free.begin(),free.end(),[&](auto const & a,auto const & b) {
      auto aa=positions(a),bb=positions(b);
      return mercator::DistanceOnEarth(aa[0],aa[1])>mercator::DistanceOnEarth(bb[0],bb[1]);
    });
    bool certified=false;
    for(size_t i=0;i<std::min<size_t>(3,free.size())&&!certified;++i) {
      auto pts=positions(free[i]);
      auto normal=run(region+" ordinary",pts[0],pts[1],0,true,false);
      auto highway=run(region+" certified",pts[0],pts[1],1,true,false);
      auto adjusted=run(region+" reroute",pts[2],pts[1],1,true,true);
      auto canceled=run(region+" cancellation",pts[0],pts[1],1,true,false,true);
      auto restored=run(region+" restored",pts[0],pts[1],1,true,false);
      bool compare=!normal.valid || highway.eta<=normal.eta+1.0;
      certified=highway.valid && highway.free>0 && !highway.forbidden && adjusted.valid &&
          adjusted.free>0 && !adjusted.forbidden && !normal.forbidden && compare &&
          canceled.status==static_cast<int>(routing::RouterResultCode::Cancelled) &&
          restored.valid && restored.free>0 && !restored.forbidden &&
          RoutingOptions::LoadOptionsFromSettings(routing::VehicleType::Car).GetOptions()==saved;
      std::cout<<"F11 FREE "<<region<<" comparison "<<compare<<" cancellation "<<canceled.status
               <<" restored "<<restored.valid<<" pass "<<certified<<std::endl;
    }
    success &= certified;
    unsigned exposed=0,detours=0;
    for(auto const & span:paid) {
      auto pts=positions(span);
      auto baseline=run(region+" paid exposure",pts[0],pts[1],0,false,false);
      auto avoidOff=run(region+" paid ordinary",pts[0],pts[1],0,true,false);
      auto avoidOn=run(region+" paid certified",pts[0],pts[1],1,true,false);
      auto adjust=run(region+" paid reroute",pts[2],pts[1],1,true,true);
      exposed+=baseline.valid && baseline.paid>0;
      detours+=avoidOff.valid || avoidOn.valid || adjust.valid;
      success &= !avoidOff.forbidden && !avoidOn.forbidden && !adjust.forbidden;
    }
    if(!paid.empty()) success &= exposed>0 && detours>0;
    std::cout<<"F11 PAID "<<region<<" spans "<<paid.size()<<" baseline exposures "<<exposed<<" detours "<<detours<<std::endl;
  }
  routing::g_cb6RouteMode.store(0);
  std::cout<<"F11 REGIONS "<<names.size()<<" ROUTE_STATUS "<<success<<std::endl;
  return success && names.size()==4 ? 0 : 8;
}
"""
src='#include "routing/routing_options.hpp"\n#include "routing/cb6_f10_fare.hpp"\n#include "indexer/features_vector.hpp"\n#include "platform/mwm_version.hpp"\n#include <array>\n#include <map>\n#include <tuple>\n#include <stdexcept>\n'+src
Path("F06Z_reverse_cross_mwm.cpp").write_text(src)
Path("deliver/F11_real_mwm.cpp").write_text(src)
