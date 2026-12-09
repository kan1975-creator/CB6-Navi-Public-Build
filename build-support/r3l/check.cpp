#include "cb6_c_tariff.hpp"
#include <fstream>
#include <iterator>
using namespace routing::cb6;
int main(int argc, char ** argv)
{
  if (argc != 2) return 1;
  std::ifstream file(argv[1], std::ios::binary);
  Table table(std::string{std::istreambuf_iterator<char>(file), {}});
  if (Region("Japan_Hokkaido Region_Sapporo") != 3 || Region("West") != -1) return 2;
  if (table.Lookup(260830, 7, 0, true) != Fare::Paid ||
      table.Lookup(260830, 7, 0, false) != Fare::Free ||
      table.Lookup(260830, 7, 1, true) != Fare::Unknown ||
      table.Lookup(260830, 8, 0, true) != Fare::Ordinary ||
      table.Lookup(260830, 9, 0, true) != Fare::Unknown ||
      table.Lookup(260831, 7, 0, true) != Fare::Unknown ||
      Table("invalid").Lookup(260830, 7, 0, false) != Fare::Unknown) return 3;
}
