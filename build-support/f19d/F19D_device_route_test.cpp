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
  // The product catalog has IDs for uninstalled countries. Before F19D
  // the unconditional GetHandle for this first entry aborted both modes.
  platform::CountryFile const unloaded("Abkhazia");
  ids->RegisterFile(unloaded);
  if(ds.IsLoaded(unloaded)) return 6;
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
  RoutingOptionSetter settings(RoutingOptions::Toll | RoutingOptions::Ferry | RoutingOptions::Dirty,VehicleType::Car);
  auto const from = mercator::FromLatLon(43.0540042,141.338437);
  auto const to = mercator::FromLatLon(43.9299175,141.67004);
  RouterDelegate delegate;
  Route result("f19d-product",1);
  auto code=router.CalculateRoute(Checkpoints(from,to),m2::PointD::Zero(),false,delegate,result);
  if(code!=RouterResultCode::NoError || !result.IsValid()) {std::cerr<<"initial status "<<int(code)<<std::endl;return 20;}
  auto others=result.TakeCb6Alternatives();
  std::vector<Route const *> routes{&result};
  for(auto const & ptr:others) routes.push_back(ptr.get());
  unsigned mask=0;
  std::vector<std::map<Segment,double>> roadSets;
  std::vector<size_t> ordinary;
  size_t certified=0;
  for(size_t i=0;i<routes.size();++i) {
    auto const & r=*routes[i];
    if(!r.IsValid() || !r.GetCb6PolicyMask()) return 21;
    for(size_t j=0;j<i;++j) if(r.Cb6SameDirectedPath(*routes[j])) return 22;
    if((r.GetCb6PolicyMask() & 2u) && !r.HasCb6CertifiedFree()) return 23;
    std::map<Segment,double> roadSet;
    double previous=0.0;
    double certifiedMetres=0.0;
    bool motorway=false;
    for(auto const & rs:r.GetRouteSegments()) {
      auto const & seg=rs.GetSegment();
      auto const distance=rs.GetDistFromBeginningMeters();
      auto const length=std::max(0.0,distance-previous);
      previous=distance;
      if(!seg.IsRealSegment() || !ids->ContainsFileForMwm(seg.GetMwmId())) continue;
      roadSet.emplace(seg.IsForward()?seg:seg.GetReversed(),length);
      auto const types=rs.GetRoadTypes();
      motorway |= types.Has(RoutingOptions::Motorway);
      if(types.Has(RoutingOptions::Ferry) || types.Has(RoutingOptions::Dirty)) return 27;
      if(types.Has(RoutingOptions::Motorway)) {
        certifiedMetres+=length;
        if(certifiedMetres==length) {
          auto const ll=mercator::ToLatLon(rs.GetJunction().GetPoint());
          std::cout<<"F19D motorway entry "<<ll.m_lat<<","<<ll.m_lon<<std::endl;
        }
      }
      auto const region=ids->GetFile(seg.GetMwmId()).GetName();
      if(cb6::F10Contains(cb6::kF10Paid,seg,region)) return 24;
      if((r.GetCb6PolicyMask() & 4u) && rs.GetRoadTypes().Has(RoutingOptions::Motorway)) return 25;
      if(!r.HasCb6CertifiedFree() && rs.GetRoadTypes().Has(RoutingOptions::Toll)) return 28;
    }
    if(r.HasCb6CertifiedFree() && motorway && certifiedMetres>0.0) ++certified;
    if(!motorway && !r.HasCb6CertifiedFree()) ordinary.push_back(i);
    roadSets.push_back(std::move(roadSet));
    mask |= r.GetCb6PolicyMask();
    std::cout << "F19D DEVICE actual candidate " << i << " mask " << r.GetCb6PolicyMask()
              << " distance " << r.GetTotalDistanceMeters() << " ETA " << r.GetTotalTimeSec()
              << " segments " << r.GetRouteSegments().size() << " certified " << r.HasCb6CertifiedFree() << std::endl;
  }
  std::cout << "F19D DEVICE distinct=" << routes.size() << " mask=" << mask << std::endl;
  if(routes.size()!=3 || (mask&7u)!=7u || certified<1 || ordinary.size()<2) return 26;
  auto const & a=roadSets[ordinary[0]], &b=roadSets[ordinary[1]];
  double am=0,bm=0,overlap=0;
  for(auto const & v:a) {am+=v.second; if(b.count(v.first)) overlap+=std::min(v.second,b.at(v.first));}
  for(auto const & v:b) bm+=v.second;
  std::cout<<"F19D ordinary overlap metres "<<overlap<<" of "<<am<<" and "<<bm<<std::endl;
  if(am<=0 || bm<=0 || overlap>0.75*std::min(am,bm)) return 29;
  // New policy 3 reroute: retain the ordinary policy and avoid motorway.
  auto alt=std::find_if(routes.begin(),routes.end(),[](Route const* r) {
    return (r->GetCb6PolicyMask() & 8u) && !r->HasCb6CertifiedFree();
  });
  if(alt!=routes.end()) {
    Route reroute("f19d-reroute",2);
    reroute.SetCb6Policy(3);
    auto rc=router.CalculateRoute(Checkpoints(from,to),m2::PointD::Zero(),false,delegate,reroute);
    if(rc!=RouterResultCode::NoError || !reroute.IsValid() || reroute.GetCb6Policy()!=3) return 30;
    for(auto const & rs:reroute.GetRouteSegments()) {
      auto const types=rs.GetRoadTypes();
      if(types.Has(RoutingOptions::Motorway) || types.Has(RoutingOptions::Toll) ||
         types.Has(RoutingOptions::Ferry) || types.Has(RoutingOptions::Dirty)) return 31;
    }
    std::cout<<"F19D ordinary alternate reroute policy retained PASS"<<std::endl;
  }
  std::cout<<"F19D DEVICE three distinct actual routes, two ordinary and one certified PASS"<<std::endl;
  return 0;
}
