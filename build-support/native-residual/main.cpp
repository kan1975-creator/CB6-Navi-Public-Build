#include "residual_edges.hpp"
#include "indexer/data_source.hpp"
#include "indexer/classificator_loader.hpp"
#include "platform/platform.hpp"
#include "platform/local_country_file.hpp"
#include "platform/mwm_version.hpp"
#include "routing/data_source.hpp"
#include "routing/edge_estimator.hpp"
#include "routing/traffic_stash.hpp"
#include "routing_common/car_model.hpp"
#include "traffic/traffic_cache.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
int main(int argc,char **argv) {
 try {
  if(argc!=5) return 2;
  auto path=std::filesystem::absolute(argv[1]);
  GetPlatform().SetResourceDir(std::string(argv[2])+"/");
  classificator::Load();
  FrozenDataSource ds;
  platform::CountryFile country(path.stem().string());
  platform::LocalCountryFile local(path.parent_path().string(),country,261101);
  local.SyncWithDisk();
  auto reg=ds.RegisterMap(local);
  if(!reg.first.IsAlive()) throw std::runtime_error("map registration failed");
  auto ids=std::make_shared<routing::NumMwmIds>();
  ids->RegisterFile(country);
  auto id=ids->GetId(country);
  routing::MwmDataSource source(ds,ids);
  if(version::MwmVersion::Read(source.GetMwmValue(id).m_cont).GetVersion()!=261101) throw std::runtime_error("MWM version mismatch");
  auto factory=std::make_shared<routing::CarModelFactory>([](std::string const &){return std::string{};});
  traffic::TrafficCache cache;
  auto stash=std::make_shared<routing::TrafficStash>(cache,ids);
  auto estimator=routing::EdgeEstimator::Create(routing::VehicleType::Car,routing::CarModel::AllLimitsInstance(),stash,&ds,ids);
  auto loader=routing::IndexGraphLoader::Create(routing::VehicleType::Car,false,factory,estimator,source);
  std::ifstream keys(argv[3]); std::ofstream out(argv[4]);
  if(!keys || !out) throw std::runtime_error("open failed");
  cb6::ExtractResidualEdges(*loader,id,keys,out);
  return 0;
 } catch(std::exception const & e) {std::cerr<<e.what()<<'\n';return 1;}
}
