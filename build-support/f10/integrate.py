from pathlib import Path
import re
root=Path('comaps/libs/routing')
def edit(name,fn):
 p=root/name
 p.write_text(fn(p.read_text()))
def one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def graph(s):
 s='#include "routing/cb6_f10_fare.hpp"\n'+s
 s=one(s,'  if (road.SuitableForOptions(m_avoidRoutingOptions)) return true;', '  if (segment.IsRealSegment() && m_avoidRoutingOptions.Has(RoutingOptions::Option::Toll) && cb6::F10Contains(cb6::kF10Paid, segment, m_cb6FareRegion)) return false;\n  if (road.SuitableForOptions(m_avoidRoutingOptions)) return true;')
 # Existing 42-key switch must remain Sapporo-only.
 s=one(s,'  switch (segment.GetFeatureId()) {','  if (cb6::F10Contains(cb6::kF10Free, segment, m_cb6FareRegion)) return true;\n  if (m_cb6FareRegion != "Japan_Hokkaido Region_Sapporo") return false;\n  switch (segment.GetFeatureId()) {')
 return s
edit('index_graph.cpp',graph)
edit('index_graph.hpp',lambda s:one(one('#include <string>\n'+s,'  void SetCb6OfficialFreeEnabled(bool enabled)', '  void SetCb6FareRegion(std::string region) { m_cb6FareRegion = region; }\n  void SetCb6OfficialFreeEnabled(bool enabled)'), '  bool m_cb6OfficialFreeEnabled = false;', '  std::string m_cb6FareRegion;\n  bool m_cb6OfficialFreeEnabled = false;'))
def loader(s):
 a='    graph->SetCb6OfficialFreeEnabled(m_cb6OfficialFreeEnabled && handle.IsAlive() && handle.GetInfo()->GetVersion() == 261101 && value->GetCountryFileName() == "Japan_Hokkaido Region_Sapporo");'
 b='    auto const region = value->GetCountryFileName();\n    bool const eligible = handle.IsAlive() && handle.GetInfo()->GetVersion() == 261101 && region.find("Japan_Hokkaido Region_") == 0;\n    if (eligible && m_cb6OfficialFreeEnabled) graph->SetCb6FareRegion(region);\n    graph->SetCb6OfficialFreeEnabled(m_cb6OfficialFreeEnabled && eligible);'
 return one(s,a,b)
edit('index_graph_loader.cpp',loader)
def router(s):
 s='#include "routing/cb6_f10_fare.hpp"\n'+s
 s=one(s,'  return std::any_of(kCb6OfficialFreeKeys.begin()', '  if (cb6::F10Contains(cb6::kF10Free, seg, region)) return true;\n  return std::any_of(kCb6OfficialFreeKeys.begin()')
 pos=s.index('static bool Cb6IsOfficialFreeMember')
 # helper takes data source generically, exact map version.
 s=s[:pos]+'''template <class D> static bool Cb6F10Paid(Segment const & seg, D & source)
{
  if (!seg.IsRealSegment()) return false;
  auto const & handle = source.GetHandle(seg.GetMwmId());
  return handle.IsAlive() && handle.GetInfo()->GetVersion() == 261101 &&
    cb6::F10Contains(cb6::kF10Paid, seg, handle.GetInfo()->GetCountryName());
}
'''+s[pos:]
 s=one(s,'if (types.Has(RoutingOptions::Option::Toll) && !member)', 'if (Cb6F10Paid(seg, m_dataSource) || (types.Has(RoutingOptions::Option::Toll) && !member))')
 s=one(s,'toll |= types.Has(RoutingOptions::Option::Toll) && !member;', 'toll |= Cb6F10Paid(seg, m_dataSource) || (types.Has(RoutingOptions::Option::Toll) && !member);')
 return s
edit('index_router.cpp',router)
