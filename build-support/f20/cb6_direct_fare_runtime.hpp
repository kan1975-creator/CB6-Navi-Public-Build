#pragma once
#include "cb6_direct_fare_source.hpp"
#include "coding/sha1.hpp"
#include <algorithm>
#include <array>
#include <filesystem>
#include <cstdlib>
#include <iterator>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <regex>
#include <set>
#include <sstream>
#include <tuple>
#include <zlib.h>

namespace routing::cb6::direct_fare {
namespace fs=std::filesystem;
struct RegionIdentity { std::string_view name, mapSha, tariffSha; uint64_t bytes; };
inline constexpr std::array<RegionIdentity,4> kRegions={{
 {"Japan_Hokkaido Region_East","5cb9fa4ceffe85be935e21a8ebe9fa2aacd4617c","fa25b3d739d43ddcd1c1884285d89cd343f7a117",40435132},
 {"Japan_Hokkaido Region_North","8daa87aae6aa67886fbc11bb404948e88d9f85fa","ee8ee3c407f650eddc2294ce9f2191e4f9ee62b3",53294712},
 {"Japan_Hokkaido Region_Sapporo","3fd6e8e9dc78ae120f3a2ebce64864ff4e954963","690f7cd6f0a30d66aa51b39d9b6e09b1f999c015",76435111},
 {"Japan_Hokkaido Region_West","15fad70d7a12811acc741586e91c464ffa605ed0","f8b5ca80ffffe6357d00a9ca54cde91a8c32a33f",36546843}
}};
inline std::string Sha1Hex(std::string const & path) {
  auto const hash=coding::SHA1::Calculate(path);
  std::string out; out.reserve(40);
  for(auto b:hash) {out+="0123456789abcdef"[b>>4];out+="0123456789abcdef"[b&15];}
  return out;
}
inline bool VerifiedMapFile(std::string_view region,std::string const & path,int64_t version) {
  auto it=std::find_if(kRegions.begin(),kRegions.end(),[&](auto const & r){return r.name==region;});
  if(it==kRegions.end() || version!=261101) return false;
  std::error_code ec; auto size=fs::file_size(path,ec);
  return !ec && size==it->bytes && Sha1Hex(path)==it->mapSha;
}
class RuntimeSource {
  using Key=std::tuple<std::string,uint32_t,uint32_t,bool>;
  using LocalKey=std::tuple<uint32_t,uint32_t,bool>;
  fs::path m_root;
  std::set<Key> m_free,m_paid;
  std::unique_ptr<FareReader> m_reader;
  static Key Own(NamedKey const & k) {return {std::string(k.region),k.feature,k.segment,k.forward};}
  static std::string Read(fs::path const & path,std::string_view sha) {
    if(!fs::is_regular_file(path) || Sha1Hex(path.string())!=sha) throw std::runtime_error("unverified official fare file");
    std::ifstream in(path); if(!in) throw std::runtime_error("missing official fare file");
    return std::string(std::istreambuf_iterator<char>(in),{});
  }
  static void ParseOfficial(std::string const & text,std::set<Key> & keys) {
    static std::regex const re(R"CB6(\{"([^"]+)",([0-9]+),([0-9]+),(true|false)\})CB6");
    for(std::sregex_iterator i(text.begin(),text.end(),re),end;i!=end;++i) {
      auto f=std::stoul((*i)[2]),s=std::stoul((*i)[3]); if(f>UINT32_MAX||s>UINT32_MAX) throw std::runtime_error("official key overflow");
      if(!keys.emplace((*i)[1].str(),uint32_t(f),uint32_t(s),(*i)[4]=="true").second) throw std::runtime_error("duplicate official key");
    }
  }
  explicit RuntimeSource(fs::path root):m_root(std::move(root)) {
    for(auto const & r:kRegions) {
      auto p=m_root/std::string(r.name)/"tariff.tsv.gz";
      if(!fs::is_regular_file(p) || Sha1Hex(p.string())!=r.tariffSha) throw std::runtime_error("invalid tariff source");
    }
    ParseOfficial(Read(m_root/"F07R_membership.txt","88ac4fd57f31ea78f0eb4742799d63701507f793"),m_free);
    auto f10=Read(m_root/"cb6_f10_fare.hpp","755efcf0bea76eeab263887f5a08f62f890c8b7e");
    auto f=f10.find("kF10Free[]"),p=f10.find("kF10Paid[]");
    if(f==std::string::npos||p==std::string::npos||p<=f) throw std::runtime_error("official table structure");
    ParseOfficial(f10.substr(f,p-f),m_free);ParseOfficial(f10.substr(p),m_paid);
    if(m_free.size()!=798||m_paid.size()!=39) throw std::runtime_error("official count");
    // F20 fixed MWM 261101 mainline membership: Honbetsu IC east side
    // (1586, five segments) and Obihiro mainline tollgate south side
    // (781, three segments). Existing map and tariff identity guards apply.
    // Do not infer ramp membership or override protected paid keys.
    for (auto const & [feature, count] : std::array<std::pair<uint32_t,uint32_t>,2>{{{1586,5},{781,3}}})
      for (uint32_t segment=0; segment<count; ++segment)
        for (bool forward : {false,true}) {
          Key key{"Japan_Hokkaido Region_East",feature,segment,forward};
          if(m_paid.count(key) || !m_free.insert(key).second)
            throw std::runtime_error("fixed membership conflict");
        }
    // Fixed MWM 261101 E62 mainline north of Fukagawa-nishi IC.
    // Counts and legal directions from saved spatial graph; no ramp inference.
    for (auto const & [feature,count,both] :
         std::array<std::tuple<uint32_t,uint32_t,bool>,14>{{
           {3466,3,false},{3467,2,false},{3468,2,false},{3471,2,false},
           {3472,2,false},{3501,1,false},{3504,1,false},{3505,1,false},
           {3508,2,false},{3509,1,false},{3510,3,false},{3511,3,false},
           {3512,3,true},{3515,14,true}}})
      for(uint32_t segment=0;segment<count;++segment)
        for(bool forward : {false,true}) {
          if(!forward && !both) continue;
          Key key{"Japan_Hokkaido Region_Sapporo",feature,segment,forward};
          if(m_paid.count(key) || !m_free.insert(key).second)
            throw std::runtime_error("fixed E62 membership conflict");
        }
    // Fixed E62 mainline component north of existing boundary cut; no ramp inference.
    for (auto const & [feature,count,mask] : std::array<std::tuple<uint32_t,uint32_t,unsigned>,156>{{
      {3479,1,3},
      {3480,1,3},
      {3481,2,2},
      {3482,2,2},
      {3483,28,2},
      {3484,28,2},
      {3485,9,2},
      {3486,9,2},
      {3487,1,2},
      {3488,1,2},
      {3498,1,3},
      {3499,1,3},
      {3500,1,3},
      {3502,1,2},
      {3503,1,2},
      {3506,1,2},
      {3507,1,2},
      {3513,1,3},
      {3514,1,3},
      {3516,7,2},
      {3517,7,2},
      {3518,1,2},
      {3519,1,2},
      {3520,1,2},
      {3521,1,2},
      {3522,1,2},
      {3523,1,2},
      {3524,1,2},
      {3525,1,2},
      {3530,1,2},
      {3531,1,2},
      {3533,1,2},
      {3534,3,2},
      {3535,1,2},
      {3536,1,2},
      {3537,1,2},
      {3540,1,2},
      {3541,3,2},
      {3542,4,2},
      {3543,2,2},
      {3544,2,2},
      {3545,1,2},
      {3546,1,2},
      {3547,1,2},
      {3548,5,2},
      {3549,5,2},
      {3553,39,3},
      {3556,1,2},
      {3557,1,2},
      {3558,1,2},
      {3559,5,2},
      {3560,3,2},
      {3562,1,2},
      {3563,2,2},
      {3564,3,2},
      {3565,3,2},
      {3566,2,2},
      {3567,2,2},
      {3568,1,3},
      {3569,1,3},
      {3570,2,3},
      {3571,1,3},
      {3572,1,3},
      {3573,5,3},
      {3574,4,3},
      {3577,5,3},
      {3580,1,3},
      {3581,10,3},
      {3584,1,2},
      {3585,1,2},
      {3586,1,3},
      {3587,1,3},
      {3588,5,2},
      {3589,5,2},
      {3590,1,2},
      {3591,1,2},
      {3592,2,2},
      {3593,2,2},
      {3594,1,2},
      {3595,1,2},
      {3596,2,2},
      {3597,1,2},
      {3598,1,2},
      {3599,1,2},
      {3600,1,2},
      {3601,1,2},
      {3602,4,2},
      {3603,4,2},
      {3604,1,2},
      {3605,1,2},
      {3606,1,3},
      {3607,1,3},
      {3608,1,3},
      {3609,3,3},
      {3610,1,3},
      {3611,1,3},
      {3612,1,3},
      {3613,4,3},
      {3614,1,3},
      {3702,11,2},
      {3703,11,2},
      {3704,1,2},
      {3705,1,2},
      {3707,3,2},
      {3708,2,2},
      {3738,3,3},
      {3739,4,3},
      {3740,3,3},
      {3741,3,3},
      {3744,3,3},
      {3745,30,3},
      {3746,1,3},
      {3747,3,3},
      {3748,5,3},
      {3750,2,3},
      {3755,12,3},
      {3756,3,3},
      {3757,4,3},
      {3758,1,3},
      {3759,2,3},
      {3760,1,3},
      {3762,2,3},
      {3764,8,3},
      {3766,1,3},
      {3772,5,3},
      {3773,2,3},
      {3775,21,3},
      {3776,1,3},
      {3777,29,3},
      {3782,4,2},
      {3784,4,2},
      {3785,2,3},
      {3786,5,3},
      {3787,1,3},
      {3788,1,3},
      {3789,2,3},
      {3790,10,3},
      {3791,2,3},
      {3792,2,2},
      {3793,2,2},
      {3794,5,2},
      {3795,5,2},
      {3799,10,2},
      {3800,9,2},
      {3802,1,2},
      {3803,1,2},
      {3805,4,2},
      {3806,4,2},
      {3807,1,2},
      {3808,1,2},
      {3809,5,2},
      {3810,5,2},
      {3811,1,2},
      {3812,1,2},
      {3813,2,2},
      {3814,2,2}
    }})
      for(uint32_t segment=0;segment<count;++segment)
        for(bool forward : {false,true}) {
          if(!(mask & (forward ? 2u : 1u))) continue;
          Key key{"Japan_Hokkaido Region_Sapporo",feature,segment,forward};
          if(m_paid.count(key) || !m_free.insert(key).second)
            throw std::runtime_error("fixed E62 continuous membership conflict");
        }
    // Candidate fixed ramp membership: five E62 components with only
    // registered free mainline and trunk endpoints, no raw toll tag.
    // Isolated validation only; independent boundary audit still required.
    for (auto const & [feature,count,mask] : std::array<std::tuple<uint32_t,uint32_t,unsigned>,33>{{
      {15410,16,2},{15411,4,3},{15412,1,2},{15413,1,2},{15414,1,2},{15415,1,2},{15416,7,2},{15417,7,2},{15418,1,2},{15419,1,2},{15420,2,2},{15421,2,2},{15422,10,2},{15522,9,2},{15523,8,2},{15524,3,2},{15525,1,2},{15526,1,2},{15527,1,2},{15528,2,2},{15529,2,2},{15530,6,2},{15531,4,2},{15532,9,2},{15533,9,2},{15534,3,2},{15535,4,2},{15644,1,2},{15645,1,2},{15732,13,2},{15733,12,2},{15734,1,2},{15735,5,2}
    }})
      for(uint32_t segment=0;segment<count;++segment)
        for(bool forward : {false,true}) {
          if(!(mask & (forward ? 2u : 1u))) continue;
          Key key{"Japan_Hokkaido Region_Sapporo",feature,segment,forward};
          if(m_paid.count(key) || !m_free.insert(key).second)
            throw std::runtime_error("fixed ramp membership conflict");
        }
    std::vector<NamedKey> free,paid;
    for(auto const & [r,f,s,d]:m_free) {if(m_paid.count({r,f,s,d})) throw std::runtime_error("official conflict");free.push_back({r,f,s,d});}
    for(auto const & [r,f,s,d]:m_paid) paid.push_back({r,f,s,d});
    m_reader=std::make_unique<FareReader>(m_root.string(),261101,free,paid);
  }
public:
  static std::shared_ptr<RuntimeSource const> Open(fs::path const & root) {
    static std::mutex mutex;static std::shared_ptr<RuntimeSource const> cached;
    std::lock_guard lock(mutex);
    if(!cached || cached->m_root!=root) cached=std::shared_ptr<RuntimeSource const>(new RuntimeSource(root));
    return cached;
  }
  // Audit original rows separately (no FareReader lookup, no generated index).
  bool Audit(std::vector<NamedKey> const & route) const {
    if(route.empty()) return false;
    std::map<std::string,std::map<LocalKey,bool>> wanted;
    for(auto const & k:route) {
      auto own=Own(k); if(m_paid.count(own)) return false;
      wanted[std::string(k.region)].emplace(LocalKey{k.feature,k.segment,k.forward},m_free.count(own)!=0);
    }
    for(auto & [region,keys]:wanted) {
      auto ri=std::find_if(kRegions.begin(),kRegions.end(),[&](auto const & r){return r.name==region;});
      if(ri==kRegions.end()) return false;
      auto p=m_root/region/"tariff.tsv.gz";
      if(Sha1Hex(p.string())!=ri->tariffSha) return false;
      auto closer=[](gzFile_s * f){gzclose(f);};
      std::unique_ptr<gzFile_s,decltype(closer)> in(gzopen(p.string().c_str(),"rb"),closer);
      if(!in) return false;
      char line[4096]; if(!gzgets(in.get(),line,sizeof line))return false;
      while(!keys.empty() && gzgets(in.get(),line,sizeof line)) {
        // Only parse the expensive status token for requested keys.
        char * end=nullptr; auto f=std::strtoul(line,&end,10); if(end==line) return false;
        char * start=end; auto s=std::strtoul(start,&end,10); if(end==start)return false;
        start=end;auto d=std::strtoul(start,&end,10);if(end==start||d>1||f>UINT32_MAX||s>UINT32_MAX)return false;
        auto it=keys.find({uint32_t(f),uint32_t(s),d!=0});if(it==keys.end())continue;
        std::istringstream row(line);std::string way,orientation,status;unsigned ff,ss,dd;
        if(!(row>>ff>>ss>>dd>>way>>orientation>>status))return false;
        if(!it->second && status!="ordinary")return false;
        keys.erase(it);
      }
      if(!keys.empty())return false;
    }
    return true;
  }
  RouteSource Bind(std::set<std::string> const & verified) const {
    return {*m_reader,[verified](std::string_view region){return std::any_of(verified.begin(),verified.end(),[&](auto const & name){return name==region;});},
      [this](auto const & route){return Audit(route);}};
  }
};
}
