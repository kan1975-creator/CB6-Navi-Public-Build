#include "routing/routing_options.hpp"
#include "routing/cb6_f10_fare.hpp"
#include "indexer/features_vector.hpp"
#include "platform/mwm_version.hpp"
#include <array>
#include <map>
#include <tuple>
#include <stdexcept>
#include "routing/index_router.hpp"
#include "routing/checkpoints.hpp"
#include "routing/router_delegate.hpp"
#include "routing/route.hpp"
#include "indexer/data_source.hpp"
#include "indexer/classificator_loader.hpp"
#include "platform/platform.hpp"
#include "platform/local_country_file.hpp"
#include "storage/country_info_getter.hpp"
#include "traffic/traffic_cache.hpp"
#include "geometry/mercator.hpp"
#include <algorithm>
#include <filesystem>
#include <iostream>
#include <string>
#include <vector>
#include <set>
#include <limits>
#include <cmath>

int main(int argc, char **argv) {
  if (argc != 5 && argc != 7) return 2;
  namespace fs=std::filesystem;
  auto dir=fs::absolute(argv[4]); fs::create_directories(dir);
  GetPlatform().SetResourceDir(std::string(argv[3])+"/");
  GetPlatform().SetWritableDirForTests(dir.string()+"/");
  GetPlatform().SetSettingsDir(dir.string()+"/");
  classificator::Load();
  auto info=storage::CountryInfoReader::CreateCountryInfoGetter(GetPlatform());
  if(!info) return 3;
  FrozenDataSource ds;
  auto ids=std::make_shared<routing::NumMwmIds>();
  auto tree=std::make_unique<m4::Tree<routing::NumMwmId>>();
  std::set<std::string> names;
  for(int i: {1,2,5,6}) {
      if(i>=argc) continue;
    auto path=fs::absolute(argv[i]);
    auto name=path.stem().string();
    platform::CountryFile country(name);
    platform::LocalCountryFile file(path.parent_path().string(),country,261101);
    file.SyncWithDisk();
    auto id=ds.RegisterMap(file).first;
    if(!id.IsAlive() || id.GetInfo()->m_version.GetVersion()!=261101) return 4;
    ids->RegisterFile(country);
    tree->Add(ids->GetId(country),info->GetLimitRectForLeaf(name));
    names.insert(name);
    std::cout<<"F06Z MWM registered "<<name<<" version "<<id.GetInfo()->m_version.GetVersion()<<std::endl;
  }
  if(names != std::set<std::string>{"Japan_Hokkaido Region_Sapporo","Japan_Hokkaido Region_West","Japan_Hokkaido Region_North","Japan_Hokkaido Region_East"}) { std::cerr<<"F16 expected four regions"<<std::endl; return 5; }
  if(names.size()!=static_cast<size_t>(argc-3)) return 5;
  std::map<std::string,std::string> paths;
  for(int i:{1,2,5,6}) if(i<argc) paths[fs::path(argv[i]).stem().string()]=argv[i];
  traffic::TrafficCache traffic;
  routing::IndexRouter router(routing::VehicleType::Car,false,
    [](std::string const & n) {return n=="Japan"?std::string():std::string("Japan");},
    [&](m2::PointD const & p) {return info->GetRegionCountryId(p);},
    [&](std::string const & n) {return info->GetLimitRectForLeaf(n);},
    ids,std::move(tree),traffic,ds);

  using namespace routing;
  RoutingOptionSetter settings(RoutingOptions::Toll,VehicleType::Car);
  auto const from = mercator::FromLatLon(43.12,141.36);
  auto const to = mercator::FromLatLon(43.93,141.67);
  RouterDelegate delegate;
  Route result("f19c-product",1);
  auto code=router.CalculateRoute(Checkpoints(from,to),m2::PointD::Zero(),false,delegate,result);
  if(code!=RouterResultCode::NoError || !result.IsValid()) {std::cerr<<"initial status "<<int(code)<<std::endl;return 20;}
  auto others=result.TakeCb6Alternatives();
  std::vector<Route const *> routes{&result};
  for(auto const & ptr:others) routes.push_back(ptr.get());
  unsigned mask=0;
  for(size_t i=0;i<routes.size();++i) {
    auto const & r=*routes[i];
    if(!r.IsValid() || !r.GetCb6PolicyMask()) return 21;
    for(size_t j=0;j<i;++j) if(r.Cb6SameDirectedPath(*routes[j])) return 22;
    if((r.GetCb6PolicyMask() & 2u) && !r.HasCb6CertifiedFree()) return 23;
    for(auto const & rs:r.GetRouteSegments()) {
      auto const & seg=rs.GetSegment();
      if(!seg.IsRealSegment() || !ids->ContainsFileForMwm(seg.GetMwmId())) continue;
      auto const region=ids->GetFile(seg.GetMwmId()).GetName();
      if(cb6::F10Contains(cb6::kF10Paid,seg,region)) return 24;
      if((r.GetCb6PolicyMask() & 4u) && rs.GetRoadTypes().Has(RoutingOptions::Motorway)) return 25;
    }
    mask |= r.GetCb6PolicyMask();
    std::cout << "F19C PRODUCT actual candidate " << i << " mask " << r.GetCb6PolicyMask()
              << " distance " << r.GetTotalDistanceMeters() << " ETA " << r.GetTotalTimeSec()
              << " segments " << r.GetRouteSegments().size() << " certified " << r.HasCb6CertifiedFree() << std::endl;
  }
  std::cout << "F19C PRODUCT distinct=" << routes.size() << " mask=" << mask << std::endl;
  if(routes.size()<2 || routes.size()>3 || (mask&7u)!=7u) return 26;
  // Explicit product request from an adjusted start; no isolated test switch.
  for(int policy:{1,2}) {
    Route reroute("f19c-product-reroute",2+policy);
    reroute.SetCb6Policy(policy);
    RouterDelegate d;
    auto const start=mercator::FromLatLon(43.121,141.361);
    auto const status=router.CalculateRoute(Checkpoints(start,to),m2::PointD::Zero(),true,d,reroute);
    std::cout << "F19C PRODUCT reroute policy " << policy << " status " << int(status) << std::endl;
    if(status!=RouterResultCode::NoError || !reroute.IsValid() || reroute.GetCb6Policy()!=policy) return 27;
    if(policy==1 && !reroute.HasCb6CertifiedFree()) return 28;
    for(auto const & rs:reroute.GetRouteSegments()) {
      auto const & seg=rs.GetSegment();
      if(!seg.IsRealSegment() || !ids->ContainsFileForMwm(seg.GetMwmId())) continue;
      auto const region=ids->GetFile(seg.GetMwmId()).GetName();
      if(cb6::F10Contains(cb6::kF10Paid,seg,region)) return 29;
      if(policy==2 && rs.GetRoadTypes().Has(RoutingOptions::Motorway)) return 30;
    }
  }
  RouterDelegate cancelled;
  cancelled.Cancel();
  Route noRoute("cancelled",10);
  auto const cancel=router.CalculateRoute(Checkpoints(from,to),m2::PointD::Zero(),false,cancelled,noRoute);
  if(cancel!=RouterResultCode::Cancelled || noRoute.IsValid() || g_cb6RouteMode.load()!=0) return 31;
  std::cout<<"F19C PRODUCT native candidate and policy checks PASS; UI runtime not tested"<<std::endl;
  return 0;
}
