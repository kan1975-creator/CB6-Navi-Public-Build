#pragma once
#include "cb6_direct_fare_graph.hpp"
#include <algorithm>
#include <cstdint>
#include <tuple>
#include <vector>
#include <stdexcept>
namespace routing::cb6::direct_fare {
struct Key {
  uint32_t region, feature, segment;
  bool forward;
  auto Tie() const { return std::tie(region,feature,segment,forward); }
  bool operator<(Key const & b) const {return Tie()<b.Tie();}
  bool operator==(Key const & b) const {return Tie()==b.Tie();}
};
struct Row { Key key; Fare fare; };
class ReadOnlyIndex {
  std::vector<Row> m_base, m_official;
  bool m_versionMatches;
  static Fare Find(std::vector<Row> const & rows, Key const & key) {
    auto it=std::lower_bound(rows.begin(),rows.end(),key,
      [](Row const & row,Key const & k){return row.key<k;});
    return it!=rows.end() && it->key==key ? it->fare : Fare::Missing;
  }
  static void Check(std::vector<Row> const & rows) {
    for (size_t i=1;i<rows.size();++i)
      if (!(rows[i-1].key<rows[i].key)) throw std::invalid_argument("unsorted or duplicate directed key");
  }
public:
  ReadOnlyIndex(uint32_t version,std::vector<Row> base,std::vector<Row> official)
    :m_base(std::move(base)),m_official(std::move(official)),m_versionMatches(version==261101) {
    Check(m_base); Check(m_official);
  }
  Evidence Get(Key const & key,bool chargeable) const {
    return {Find(m_official,key),Find(m_base,key),m_versionMatches,chargeable};
  }
};
}
