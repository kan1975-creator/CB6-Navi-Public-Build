#include "routing/index_router.hpp"
#include <fstream>
#include <iostream>
using Router = routing::IndexRouter;
using Index = Router::Cb6VersionedIndex;
int main(int argc, char **argv)
{
  if (argc != 5) return 2;
  std::string country=argv[1];
  std::ifstream inventory(argv[2]), input(argv[3]);
  std::ofstream publication(argv[4]);
  publication.exceptions(std::ios::badbit | std::ios::failbit);
  std::set<Index::Key> expected;
  uint32_t feature, segment;
  bool forward;
  while (inventory >> feature >> segment >> forward)
    if (!expected.emplace(country,260830,feature,segment,forward).second) return 3;
  Index::Records records;
  bool oneWay, paid;
  int kind;
  int64_t firstJoint,lastJoint,way;
  while (input >> feature >> segment >> oneWay >> paid >> kind >> firstJoint >> lastJoint >> way)
  {
    Router::Cb6TollAttributes attr;
    attr.motorwayOrLink = kind != 0;
    if (paid) attr.general = Router::Cb6TollEvidence::VerifiedPaid;
    for (bool f : {true,false})
    {
      if (!f && oneWay) continue;
      if (!records.emplace(Index::Key{country,260830,feature,segment,f},attr).second) return 4;
    }
  }
  Index index;
  if (!input.eof() || !inventory.eof() || !index.InstallChecked(std::move(records),expected)) return 5;
  for (auto const & [c,v,id,s,f] : expected)
  {
    Router::Cb6TollAttributes attr;
    if (!index.Lookup(c,v,id,s,f,attr)) return 6;
    publication << id << ' ' << s << ' ' << f << ' ' << attr.motorwayOrLink << ' '
                << (attr.general==Router::Cb6TollEvidence::VerifiedPaid) << '\n';
  }
  std::cout << country << " InstallChecked PASS directions=" << expected.size() << '\n';
}
