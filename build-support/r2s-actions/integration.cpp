#include "routing/index_router.hpp"
#include "routing_common/num_mwm_id.hpp"
#include "indexer/data_source.hpp"
#include "traffic/traffic_cache.hpp"
#include "routing/fake_graph.hpp"
#include "indexer/classificator_loader.hpp"
#include "platform/platform.hpp"
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <filesystem>

static void Require(bool ok, char const * message)
{
  if (!ok) throw std::runtime_error(message);
}
static void TestNotification(bool deregister, std::string const & directory)
{
  FrozenDataSource source;
  traffic::TrafficCache traffic;
  platform::CountryFile country("minsk-pass");
  platform::LocalCountryFile file(directory, country, 260830);
  file.SyncWithDisk();
  Require(file.OnDisk(MapFileType::Map), "fixture missing");
  if (deregister)
    Require(source.RegisterMap(file).second == MwmSet::RegResult::Success, "fixture initial registration");
  auto ids = std::make_shared<routing::NumMwmIds>();
  ids->RegisterFile(country);
  routing::IndexRouter router(routing::VehicleType::Car, false,
    [](std::string const &) { return std::string{}; },
    [](m2::PointD const &) { return std::string{}; },
    [](std::string const &) { return m2::RectD{}; },
    ids, std::make_unique<m4::Tree<routing::NumMwmId>>(), traffic, source);
  using Router = routing::IndexRouter;
  auto index = std::make_shared<Router::Cb6VersionedIndex>();
  Router::Cb6VersionedIndex::Key affected{"minsk-pass",260830,1,0,true};
  Router::Cb6VersionedIndex::Key unaffected{"R2S-control",260830,1,0,true};
  Router::Cb6TollAttributes attrs;
  Require(index->InstallChecked({{affected,attrs},{unaffected,attrs}}, {affected,unaffected}), "fixture index install");
  Require(router.SetCb6VersionedTollIndex(index,true), "isolated router observer install");
  if (deregister)
    Require(source.DeregisterMap(country), "fixture deregistration");
  else
    Require(source.RegisterMap(file).second == MwmSet::RegResult::Success, "fixture registration");
  Require(!index->Lookup("minsk-pass",260830,1,0,true,attrs), "affected entry survived event");
  Require(index->Lookup("R2S-control",260830,1,0,true,attrs), "unrelated entry lost");
  std::cout << (deregister ? "DEREGISTER" : "REGISTER") << " notification PASS\n";
}
static void TestConnector()
{
  using namespace routing;
  FakeGraph graph;
  Segment start(kFakeNumMwmId, 0, 1, true), part(kFakeNumMwmId, 0, 2, true),
          finish(kFakeNumMwmId, 0, 3, true), unknown(kFakeNumMwmId, 0, 4, true);
  Segment real(1, 42, 3, false), resolved;
  LatLonWithAltitude a(ms::LatLon(43.0,141.0),0), b(ms::LatLon(43.001,141.0),0),
                     c(ms::LatLon(43.002,141.0),0), d(ms::LatLon(43.003,141.0),0);
  graph.AddStandaloneVertex(start, FakeVertex(kFakeNumMwmId,a,b,FakeVertex::Type::PureFake));
  graph.AddVertex(start,part,FakeVertex(1,b,c,FakeVertex::Type::PartOfReal),true,true,real);
  graph.AddVertex(part,finish,FakeVertex(kFakeNumMwmId,c,d,FakeVertex::Type::PureFake),true,false,real);
  Require(graph.IsPureFake(start) && graph.IsPureFake(finish), "pure connector classification");
  Require(!graph.IsPureFake(part) && !graph.IsPureFake(unknown), "nonconnector classification");
  Require(graph.FindReal(part,resolved) && resolved == real && !resolved.IsForward(), "directed real mapping");
  Require(!graph.FindReal(start,resolved) && !graph.FindReal(unknown,resolved), "unexpected real mapping");
  Require(graph.GetEdges(start,true).count(part)==1 && graph.GetEdges(part,false).count(start)==1 &&
          graph.GetEdges(part,true).count(finish)==1 && graph.GetEdges(finish,false).count(part)==1 &&
          graph.GetEdges(start,true).count(finish)==0, "connector topology");
  std::cout << "CONNECTOR topology PASS\n";
}
int main(int argc, char ** argv)
{
  try {
    Require(argc==2,"fixture directory argument required");
    GetPlatform().SetResourceDir(std::string(argv[1])+"/");
    classificator::Load();
    TestNotification(false,argv[1]);
    TestNotification(true,argv[1]);
    TestConnector();
    return EXIT_SUCCESS;
  } catch (std::exception const & e) {
    std::cerr << e.what() << '\n';
    return EXIT_FAILURE;
  }
}
