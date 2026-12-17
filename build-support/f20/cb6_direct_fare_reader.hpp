#pragma once
#include "cb6_direct_fare_policy.hpp"
#include <array>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>
namespace routing::cb6::direct_fare {
struct NamedKey { std::string_view region; uint32_t feature, segment; bool forward; };
class FareReader {
  struct Run { uint64_t first; uint32_t length; Fare fare; };
  std::array<std::vector<Run>,4> m_base, m_official;
  static int Region(std::string_view);
  static uint64_t Encode(uint32_t, uint32_t, bool);
  static Fare Find(std::vector<Run> const &, uint64_t);
  static void Append(std::vector<Run> &, uint64_t, Fare);
public:
  // Reads the supplied immutable gzip tables; never writes any index.
  // Caller must verify MWM identity against the original maps.json before use.
  FareReader(std::string const & directory, uint32_t version,
             std::vector<NamedKey> const & officialFree, std::vector<NamedKey> const & officialPaid);
  Evidence Get(NamedKey const &, bool nativeChargeable) const;
  size_t MemoryBytes() const;
};
}
