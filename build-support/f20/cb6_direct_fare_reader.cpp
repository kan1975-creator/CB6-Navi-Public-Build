#include "cb6_direct_fare_reader.hpp"
#include <algorithm>
#include <cstdio>
#include <limits>
#include <memory>
#include <stdexcept>
#include <zlib.h>
namespace routing::cb6::direct_fare {
namespace {
constexpr std::array<std::string_view,4> regions={"Japan_Hokkaido Region_East","Japan_Hokkaido Region_North",
  "Japan_Hokkaido Region_Sapporo","Japan_Hokkaido Region_West"};
Fare Parse(std::string_view s) {
  if(s=="ordinary") return Fare::Ordinary;
  if(s=="free") return Fare::Free;
  if(s=="paid") return Fare::Paid;
  if(s=="unknown") return Fare::Unknown;
  throw std::runtime_error("invalid tariff status");
}
struct GzClose {void operator()(gzFile_s * f) const {gzclose(f);}};
}
int FareReader::Region(std::string_view s) {
  auto it=std::find(regions.begin(),regions.end(),s);
  return it==regions.end() ? -1 : static_cast<int>(it-regions.begin());
}
uint64_t FareReader::Encode(uint32_t feature,uint32_t segment,bool forward) {
  if(segment>0x7fffffffU) throw std::runtime_error("segment out of range");
  return (uint64_t(feature)<<32)|(uint64_t(segment)<<1)|uint64_t(forward);
}
Fare FareReader::Find(std::vector<Run> const & runs,uint64_t k) {
  auto it=std::upper_bound(runs.begin(),runs.end(),k,[](uint64_t a,Run const & b){return a<b.first;});
  if(it==runs.begin()) return Fare::Missing;
  --it;
  return k-it->first<it->length?it->fare:Fare::Missing;
}
void FareReader::Append(std::vector<Run> & runs,uint64_t k,Fare fare) {
  if(!runs.empty()) {
    auto & b=runs.back();
    if(k<=b.first || k-b.first<b.length) throw std::runtime_error("duplicate/unsorted directed key");
    if(k-b.first==b.length && b.fare==fare && b.length!=std::numeric_limits<uint32_t>::max()) {++b.length;return;}
  }
  runs.push_back({k,1,fare});
}
FareReader::FareReader(std::string const & directory,uint32_t version,
                       std::vector<NamedKey> const & free,std::vector<NamedKey> const & paid) {
  if(version!=261101) throw std::runtime_error("MWM version mismatch");
  uint64_t count=0;
  for(size_t i=0;i<regions.size();++i) {
    auto path=directory+"/"+std::string(regions[i])+"/tariff.tsv.gz";
    std::unique_ptr<gzFile_s,GzClose> file(gzopen(path.c_str(),"rb"));
    if(!file) throw std::runtime_error("missing tariff table: "+path);
    char line[4096];
    if(!gzgets(file.get(),line,sizeof line) || std::string_view(line)!="feature segment forward way orientation status rule\n")
      throw std::runtime_error("tariff header mismatch");
    while(gzgets(file.get(),line,sizeof line)) {
      uint32_t feature,segment,dir; unsigned long long way; int orientation,n=0; char status[32],rule[256];
      if(sscanf(line,"%u %u %u %llu %d %31s %255s %n",&feature,&segment,&dir,&way,&orientation,status,rule,&n)!=7 ||
         dir>1 || n<=0 || line[n]!='\0') throw std::runtime_error("malformed tariff row");
      Append(m_base[i],Encode(feature,segment,dir!=0),Parse(status)); ++count;
    }
    int err=0; gzerror(file.get(),&err);
    if(err!=Z_OK && err!=Z_STREAM_END) throw std::runtime_error("gzip read error");
    m_base[i].shrink_to_fit();
  }
  if(count!=8219782) throw std::runtime_error("incomplete directed tariff tables");
  std::array<std::vector<std::pair<uint64_t,Fare>>,4> evidence;
  auto collect=[&](auto const & keys,Fare fare) {
    for(auto const & k:keys) {
      int i=Region(k.region); if(i<0) throw std::runtime_error("unknown official region");
      auto key=Encode(k.feature,k.segment,k.forward);
      if(Find(m_base[i],key)==Fare::Missing) throw std::runtime_error("official key absent from map index");
      evidence[i].emplace_back(key,fare);
    }
  };
  collect(free,Fare::Free);collect(paid,Fare::Paid);
  for(size_t i=0;i<regions.size();++i) {
    auto & rows=evidence[i];std::sort(rows.begin(),rows.end());
    for(size_t j=0;j<rows.size();) {
      auto [key,fare]=rows[j++];
      while(j<rows.size() && rows[j].first==key) {if(rows[j].second!=fare) fare=Fare::Conflict;++j;}
      Append(m_official[i],key,fare);
    }
    m_official[i].shrink_to_fit();
  }
}
Evidence FareReader::Get(NamedKey const & k,bool chargeable) const {
  int i=Region(k.region);if(i<0 || k.segment>0x7fffffffU) return {};
  auto key=Encode(k.feature,k.segment,k.forward);
  return {Find(m_official[i],key),Find(m_base[i],key),true,chargeable};
}
size_t FareReader::MemoryBytes() const {
  size_t bytes=sizeof(*this);
  for(auto const & v:m_base) bytes+=v.capacity()*sizeof(Run);
  for(auto const & v:m_official) bytes+=v.capacity()*sizeof(Run);
  return bytes;
}
}
