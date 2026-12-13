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
namespace routing { void Cb6F06YEnableIsolatedRouteTest(); unsigned Cb6F06YIsolatedSearchCalls(); }
int main(int argc, char **argv) {
  if (argc != 6) return 2;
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
  for(int i=1;i<=2;i++) {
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
  if(names != std::set<std::string>{"Japan_Hokkaido Region_Sapporo","Japan_Hokkaido Region_West"}) return 5;
  // Only retry previously failed reverse cases; forward PASS is inherited.
  struct Pt { double lat,lon; };
  struct Point { m2::PointD p; std::string country; Pt ll; };
  auto point=[&](double lat,double lon) {
    auto p=mercator::FromLatLon(lat,lon);
    return Point{p,info->GetRegionCountryId(p),{lat,lon}};
  };
  std::vector<std::pair<Point,Point>> reverseCases{
    {point(43.193,141.013),point(43.165,141.107)},
    {point(42.882,141.05),point(42.9134,141.1063)},
    {point(43.193,141.013),point(43.1505,141.139)}
  };
  traffic::TrafficCache traffic;
  routing::IndexRouter router(routing::VehicleType::Car,false,
    [](std::string const & n) {return n=="Japan"?std::string():std::string("Japan");},
    [&](m2::PointD const & p) {return info->GetRegionCountryId(p);},
    [&](std::string const & n) {return info->GetLimitRectForLeaf(n);},
    ids,std::move(tree),traffic,ds);
  return router.Cb6F07GReplay(ids->GetId(platform::CountryFile("Japan_Hokkaido Region_Sapporo")), argv[5]);
}
