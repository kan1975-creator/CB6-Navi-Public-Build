#include "cb6_direct_fare_reader.hpp"
#include "cb6_f10_fare.hpp"
#include <array>
#include <iostream>
#include <fstream>
#include <sstream>
#include <stdexcept>
using namespace routing::cb6::direct_fare;
using Cb6OfficialKey=NamedKey;
#include "F07R_membership.txt"
int main(int argc,char **argv) {
 if(argc!=3) return 2;
 std::vector<NamedKey> free,paid;
 for(auto const & k:kCb6OfficialFreeKeys) free.push_back(k);
 for(auto const & k:routing::cb6::kF10Free) free.push_back({k.region,k.feature,k.segment,k.forward});
 for(auto const & k:routing::cb6::kF10Paid) paid.push_back({k.region,k.feature,k.segment,k.forward});
 FareReader reader(argv[1],261101,free,paid);
 for(auto const & k:free) if(Resolve(reader.Get(k,true))!=Fare::Free) return 3;
 for(auto const & k:paid) if(Resolve(reader.Get(k,true))!=Fare::Paid) return 4;
 std::cout<<"official_free="<<free.size()<<" official_paid="<<paid.size()<<" retained_bytes="<<reader.MemoryBytes()<<"\n";
 std::ifstream input(argv[2]);std::string line;std::getline(input,line);
 size_t ordinary=0,certified=0,blocked=0,missing=0;
 while(std::getline(input,line)){
  std::istringstream in(line); std::string route,ordinal,region,feature,segment,forward,options;
  for(auto *f:{&route,&ordinal,&region,&feature,&segment,&forward,&options}) if(!std::getline(in,*f,'\t')) return 5;
  auto e=reader.Get({region,uint32_t(std::stoul(feature)),uint32_t(std::stoul(segment)),forward=="1"},(std::stoul(options)&2)!=0);
  if(e.indexed==Fare::Missing) ++missing;
  auto f=Resolve(e); if(f==Fare::Ordinary) ++ordinary;else if(f==Fare::Free) ++certified;else ++blocked;
 }
 std::cout<<"baseline_only ordinary="<<ordinary<<" official_free="<<certified<<" blocked="<<blocked<<" missing="<<missing<<"\n";
}
