"""F11 endpoint/final guard for new paid keys; change only index_router.cpp.
The earlier five East spans were logged in Run 49279830563.
Recheck only its fifth failing ordinary-mode case.
"""
from pathlib import Path
p=Path("comaps/libs/routing/index_router.cpp")
s=p.read_text()
def one(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b,1)
assert "static bool Cb6F10Paid(" in s
# Prevent the fake start/finish edges from choosing certified paid directions
# even when connectivity/previous dead-end cache considers the candidate usable.
a="    auto const segment = GetSegmentByEdge(edgeProj.first);"
s=one(s,a,a+"""
    if (m_router.m_vehicleType == VehicleType::Car &&
        RoutingOptions::LoadOptionsFromSettings(m_router.m_vehicleType).Has(RoutingOptions::Option::Toll) &&
        Cb6F10Paid(segment, m_router.m_dataSource))
      return false;""")
# The actual reconstructed paths include fake edges converted to real segments.
# Ignore no real paid direction, in either free mode, before returning/caching.
a="  vector<platform::CountryFile> speedCamProhibited;"
s=one(s,a,"""  if (m_vehicleType == VehicleType::Car &&
      RoutingOptions::LoadOptionsFromSettings(m_vehicleType).Has(RoutingOptions::Option::Toll))
  {
    for (auto const & cb6RouteSegment : route.GetRouteSegments())
    {
      if (!Cb6F10Paid(cb6RouteSegment.GetSegment(), m_dataSource))
        continue;
      LOG(LWARNING, ("CB6 F11 rejected a certified paid endpoint or reconstructed segment"));
      route.SetRouteSegments({});
      std::vector<m2::PointD> const emptyGeometry;
      route.SetGeometry(emptyGeometry.begin(), emptyGeometry.end());
      return RouterResultCode::RouteNotFound;
    }
  }

"""+a)
p.write_text(s)
Path("deliver/overlay/libs/routing/index_router.cpp").write_text(s)
# No graph instrumentation or graph PASS re-execution.
src=Path("deliver/F11_north_east_mwm.cpp").read_text()
a=src.index("    if(free.empty())")
b=src.index("  routing::g_cb6RouteMode.store(0);",a)
src=src[:a]+r"""
    if (region != "Japan_Hokkaido Region_East") continue;
    if (paid.size()!=5) return 9;
    auto const & span=paid.back();
    auto [featureId,forward,first,last]=span;
    std::cout<<"F11 FAILED_SPAN feature "<<featureId<<" forward "<<forward<<" first "<<first<<" last "<<last<<std::endl;
    auto pts=positions(span);
    auto avoidOff=run(region+" paid ordinary",pts[0],pts[1],0,true,false);
    bool noPath=avoidOff.status==5 || avoidOff.status==6 ||
                avoidOff.status==static_cast<int>(routing::RouterResultCode::RouteNotFound);
    success = !avoidOff.forbidden && avoidOff.paid==0 && (avoidOff.valid || noPath) &&
        routing::RoutingOptions::LoadOptionsFromSettings(routing::VehicleType::Car).GetOptions()==saved;
    std::cout<<"F11 RETEST paid ordinary failure corrected "<<success<<std::endl;
  }
"""+src[b:]
Path("F11_north_east_mwm.cpp").write_text(src)
Path("deliver/F11_EAST_endpoint_only.cpp").write_text(src)
