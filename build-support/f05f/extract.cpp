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

int main(int argc,char **argv)
{
  if(argc!=4) return 2;
  GetPlatform().SetResourceDir(std::string(argv[2])+"/");
  classificator::Load();
  FeaturesVectorTest mwm(argv[1]);
  auto const & container=mwm.GetContainer();
  if(version::MwmVersion::Read(container).GetVersion()!=261101) return 3;
  routing::IndexGraph graph;
  auto reader=container.GetReader(ROUTING_FILE_TAG);
  ReaderSource src(reader);
  routing::IndexGraphSerializer::Deserialize(graph,src,routing::kCarMask);
  auto const & car=routing::CarModel::AllLimitsInstance();
  auto type=[](char const *a,char const *b){return classif().GetTypeByPath({a,b});};
  auto mainline=type("highway","motorway"),link=type("highway","motorway_link"),tolled=type("hwtag","toll");
  std::ofstream out(argv[3]);
  out.exceptions(std::ios::badbit|std::ios::failbit);
  mwm.GetVector().ForEach([&](FeatureType &ft,uint32_t id){
    if (!std::set<uint32_t>{3529,3554,3737,3749,3752}.count(id)) return;
    feature::TypesHolder types(ft);
    bool road=ft.GetGeomType()==feature::GeomType::Line && car.IsRoad(types);
    bool target=road&&(types.Has(mainline)||types.Has(link)||types.Has(tolled));
    if(!target && ft.GetGeomType()!=feature::GeomType::Point) return;
    std::string classification;
    for(auto t:types){if(!classification.empty()) classification+="|";classification+=classif().GetReadableObjectName(t);}
    if(!target && classification.find("motorway")==std::string::npos && classification.find("toll")==std::string::npos && classification.find("junction")==std::string::npos) return;
    auto clean=[](std::string_view v){std::string s(v);for(auto &ch:s) if(ch=='\t'||ch=='\n'||ch=='\r') ch=' ';return s;};
    std::string names;
    ft.ForEachName([&](localisation::LanguageIndex lang,std::string_view name){names+=std::to_string(int(lang))+":"+clean(name)+"|";return base::ControlFlow::Continue;});
    std::string metadata;
    for(int i=0;i<int(feature::Metadata::FMD_COUNT);++i){
      auto v=ft.GetMetadata(static_cast<feature::Metadata::EType>(i));
      if(!v.empty()) metadata+=std::to_string(i)+":"+clean(v)+"|";
    }
    out<<"F\t"<<id<<'\t'<<classification<<'\t'<<names<<'\t'<<clean(ft.GetRef())<<'\t'<<metadata<<'\n';
    if(target){
      auto const &points=ft.GetPoints(FeatureType::BEST_GEOMETRY);
      auto joint=[&](uint32_t i)->int64_t{if(!graph.IsRoad(id))return -1;auto j=graph.GetJointId({id,i});return j==routing::Joint::kInvalidId?-1:int64_t(j);};
      for(uint32_t i=0;i+1<points.size();++i) out<<"S\t"<<id<<'\t'<<i<<'\t'<<car.IsOneWay(types)<<'\t'<<joint(i)<<'\t'<<joint(i+1)<<'\n';
    }else{
      auto p=mercator::ToLatLon(ft.GetCenter());
      out<<"P\t"<<id<<'\t'<<std::setprecision(17)<<p.m_lat<<'\t'<<p.m_lon<<'\n';
    }
  });
}
