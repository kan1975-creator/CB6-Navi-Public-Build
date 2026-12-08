#pragma once
#include <cstdint>
#include <map>
#include <set>
#include <mutex>
#include <string>
#include <tuple>
#include <utility>
namespace routing {
template<class Attributes> class Cb6TollIndex
{
public:
  using Key = std::tuple<std::string, int64_t, uint32_t, uint32_t, bool>;
  using Records = std::map<Key, Attributes>;
private:
  bool Install(Records records)
  {
    if (records.empty()) return false;
    for (auto const & [key, attrs] : records)
      if (std::get<0>(key).empty() || std::get<1>(key) <= 0) return false;
    std::lock_guard<std::mutex> lock(m_mutex);
    if (m_installed) return false;
    m_records = std::move(records);
    m_installed = true;
    return true;
  }
public:
  // Expected keys must come from an independent map inventory.
  bool InstallChecked(Records records, std::set<Key> const & expected)
  {
    if (expected.empty() || records.size() != expected.size()) return false;
    for (auto const & key : expected)
      if (records.find(key) == records.end()) return false;
    return Install(std::move(records));
  }
  bool Ready() const
  {
    std::lock_guard<std::mutex> lock(m_mutex);
    return !m_records.empty();
  }
  bool Lookup(std::string const & country, int64_t version, uint32_t feature,
              uint32_t segment, bool forward, Attributes & out) const
  {
    std::lock_guard<std::mutex> lock(m_mutex);
    auto const it = m_records.find(Key{country, version, feature, segment, forward});
    if (it == m_records.end()) return false;
    out = it->second;
    return true;
  }
  void Invalidate(std::string const & country)
  {
    std::lock_guard<std::mutex> lock(m_mutex);
    for (auto it = m_records.begin(); it != m_records.end();)
      if (std::get<0>(it->first) == country) it = m_records.erase(it);
      else ++it;
  }
  // Only call with a verified orientation correspondence.
  static Attributes Orient(Attributes attrs, bool reversed)
  {
    if (reversed)
    {
      std::swap(attrs.forward, attrs.backward);
      std::swap(attrs.hasForward, attrs.hasBackward);
    }
    return attrs;
  }
private:
  mutable std::mutex m_mutex;
  Records m_records;
  bool m_installed = false;
};
}
