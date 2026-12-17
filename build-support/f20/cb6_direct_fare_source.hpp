#pragma once
#include "cb6_direct_fare_reader.hpp"
#include "cb6_direct_fare_graph.hpp"
#include <functional>
#include <stdexcept>
#include <vector>
namespace routing::cb6::direct_fare {
// Set only by the owner of the original read-only files, after map identity verification.
// Audit must be an independent check against the original tariff evidence, not g_lookup.
struct RouteSource {
  FareReader const & reader;
  std::function<bool(std::string_view)> verifiedMap;
  std::function<bool(std::vector<NamedKey> const &)> independentAudit;
};
inline thread_local RouteSource const * g_source=nullptr;
class ScopedSource {
  RouteSource const * m_previous;
public:
  explicit ScopedSource(RouteSource const & source):m_previous(g_source) {
    if(!source.verifiedMap || !source.independentAudit) throw std::invalid_argument("missing identity/audit callback");
    g_source=&source;
  }
  ~ScopedSource(){g_source=m_previous;}
  ScopedSource(ScopedSource const&)=delete;
  ScopedSource& operator=(ScopedSource const&)=delete;
};
}
