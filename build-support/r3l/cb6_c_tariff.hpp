#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <string>
#include <string_view>

namespace routing::cb6
{
enum class Fare : unsigned char { Ordinary, Paid, Free, Unknown };
inline constexpr std::array<std::string_view, 4> kRegions{"East", "North", "West", "Sapporo"};
inline int Region(std::string_view country)
{
  if (!country.starts_with("Japan_Hokkaido Region_")) return -1;
  country.remove_prefix(std::string_view("Japan_Hokkaido Region_").size());
  auto it = std::find(kRegions.begin(), kRegions.end(), country);
  return it == kRegions.end() ? -1 : static_cast<int>(it - kRegions.begin());
}

class Table
{
  std::string m_bytes;
  static uint64_t Read(char const * p, unsigned size)
  {
    uint64_t value = 0;
    for (unsigned i = 0; i < size; ++i)
      value |= uint64_t(static_cast<unsigned char>(p[i])) << (8 * i);
    return value;
  }

public:
  explicit Table(std::string bytes = {})
  {
    if (bytes.size() < 12 || bytes.compare(0, 4, "CB6C") != 0 ||
        Read(bytes.data() + 4, 4) != 260830 ||
        bytes.size() - 12 != Read(bytes.data() + 8, 4) * 17)
      return;
    uint64_t previous = 0;
    for (size_t i = 12; i < bytes.size(); i += 17)
    {
      auto p = bytes.data() + i;
      auto first = Read(p, 8), last = Read(p + 8, 8);
      if (first > last || (i > 12 && first <= previous) || static_cast<unsigned char>(p[16]) > 3)
        return;
      previous = last;
    }
    m_bytes = std::move(bytes);
  }
  Fare Lookup(int64_t version, uint32_t feature, uint32_t segment, bool forward) const
  {
    if (m_bytes.empty() || version != 260830 || feature >= (uint32_t{1} << 31)) return Fare::Unknown;
    uint64_t key = (uint64_t(feature) << 33) | (uint64_t(forward) << 32) | segment;
    size_t low = 0, high = (m_bytes.size() - 12) / 17;
    while (low < high)
    {
      auto mid = low + (high - low) / 2;
      auto p = m_bytes.data() + 12 + mid * 17;
      if (key < Read(p, 8)) high = mid;
      else if (key > Read(p + 8, 8)) low = mid + 1;
      else return static_cast<Fare>(p[16]);
    }
    return Fare::Unknown;
  }
};
}
