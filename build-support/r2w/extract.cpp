#include "coding/point_coding.hpp"
#include "geometry/mercator.hpp"
#include "indexer/classificator.hpp"
#include "indexer/classificator_loader.hpp"
#include "indexer/features_vector.hpp"
#include "platform/mwm_version.hpp"
#include "platform/platform.hpp"
#include "routing/index_graph_serialization.hpp"
#include "routing_common/car_model.hpp"
#include "defines.hpp"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <set>

using Cell = std::pair<uint32_t,uint32_t>;
using Pair = std::pair<Cell,Cell>;
using Matches = std::map<Pair,std::set<int64_t>>;

Cell CellOf(m2::PointD const & p, uint8_t bits)
{
  auto const q = PointDToPointU(p, bits);
  return {q.x,q.y};
}

Matches ReadCandidates(std::string const & path, uint8_t bits)
{
  Matches result;
  std::ifstream in(path);
  int64_t way;
  std::string status;
  size_t count;
  while (in >> way >> status >> count)
  {
    std::optional<Cell> previous;
    for (size_t i = 0; i < count; ++i)
    {
      double lat, lon;
      if (!(in >> lat >> lon)) throw std::runtime_error("incomplete source shape");
      auto cell = CellOf(mercator::FromLatLon(lat,lon),bits);
      if (previous && *previous != cell)
      {
        result[{*previous,cell}].insert(way);
        result[{cell,*previous}].insert(-way);
      }
      previous = cell;
    }
  }
  if (!in.eof() || result.empty()) throw std::runtime_error("invalid candidate inventory");
  return result;
}

int main(int argc, char **argv)
{
  if (argc != 6) return 2;
  std::string const mode = argv[1];
  std::filesystem::path const map = argv[2];
  GetPlatform().SetResourceDir(std::string(argv[3]) + "/");
  classificator::Load();
  FeaturesVectorTest mwm(map.string());
  auto const & container = mwm.GetContainer();
  auto version = version::MwmVersion::Read(container).GetVersion();
  if (version != 260830 || mwm.GetVector().GetNumFeatures() == 0) return 3;
  routing::IndexGraph graph;
  auto reader = container.GetReader(ROUTING_FILE_TAG);
  ReaderSource src(reader);
  routing::IndexGraphSerializer::Deserialize(graph, src, routing::kCarMask);
  auto const & car = routing::CarModel::AllLimitsInstance();
  auto const & header = mwm.GetHeader();
  auto const bits = header.GetGeometryCodingParams(header.GetScalesCount()-1).GetCoordBits();
  auto const candidates = ReadCandidates(argv[4], bits);
  auto type = [](char const * a, char const * b){return classif().GetTypeByPath({a,b});};
  auto const tolled = type("hwtag","toll"), mainline = type("highway","motorway"),
             link = type("highway","motorway_link");
  std::ofstream out(argv[5]);
  out.exceptions(std::ios::badbit | std::ios::failbit);
  mwm.GetVector().ForEach([&](FeatureType &ft, uint32_t id)
  {
    if (ft.GetGeomType()!=feature::GeomType::Line) return;
    feature::TypesHolder types(ft);
    if (!car.IsRoad(types)) return;
    auto const & points = ft.GetPoints(FeatureType::BEST_GEOMETRY);
    auto joint = [&](uint32_t i)->int64_t {
      if (!graph.IsRoad(id)) return -1;
      auto j = graph.GetJointId({id,i});
      return j==routing::Joint::kInvalidId ? -1 : int64_t(j);
    };
    for (uint32_t i=0; i+1<points.size(); ++i)
    {
      bool const oneWay=car.IsOneWay(types);
      if (mode=="coordinates")
      {
        if (!types.Has(tolled) && !types.Has(mainline) && !types.Has(link)) continue;
        auto a = mercator::ToLatLon(points[i]);
        auto b = mercator::ToLatLon(points[i+1]);
        out << id << ' ' << i << ' ' << oneWay << ' ' << types.Has(tolled) << ' '
            << (types.Has(mainline)?1:types.Has(link)?2:0) << ' ' << joint(i) << ' '
            << joint(i+1) << ' ' << std::setprecision(17)
            << a.m_lat << ' ' << a.m_lon << ' ' << b.m_lat << ' ' << b.m_lon << '\n';
        continue;
      }
      if (mode=="keys")
      {
        out << id << ' ' << i << " 1\n";
        if (!oneWay) out << id << ' ' << i << " 0\n";
        continue;
      }
      auto found = candidates.find({CellOf(points[i],bits),CellOf(points[i+1],bits)});
      int64_t match=0;
      if (found!=candidates.end() && found->second.size()==1) match=*found->second.begin();
      out << id << ' ' << i << ' ' << oneWay << ' ' << types.Has(tolled) << ' '
          << (types.Has(mainline)?1:types.Has(link)?2:0) << ' ' << joint(i) << ' '
          << joint(i+1) << ' ' << match << '\n';
    }
  });
  out.close();
  std::cout << map.stem() << " internal_version=" << version << " mode=" << mode << '\n';
}
