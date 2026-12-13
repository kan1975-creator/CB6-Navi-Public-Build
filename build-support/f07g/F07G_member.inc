int IndexRouter::Cb6F07GReplay(NumMwmId id, char const * path)
{
  auto graph = MakeWorldGraph();
  auto & index = graph->GetIndexGraph(id);
  std::ifstream input(path);
  if (!input) return 7;
  std::string key, last;
  uint32_t feature, segment; unsigned forward;
  std::optional<Segment> prev;
  std::vector<uint32_t> history;
  bool unknown = true, rejected = false;
  double elapsed = 0;
  unsigned steps = 0, count = 0;
  auto finish = [&] { if (!last.empty()) { ++count; std::cout << last << '\t' << steps << '\t' << (rejected ? "rejected" : "prefix_limited_replay") << '\n'; } };
  while (input >> key >> feature >> segment >> forward)
  {
    if (key != last) { finish(); last = key; prev.reset(); history.clear(); unknown = true; rejected = false; elapsed = 0; steps = 0; }
    Segment real(id, feature, segment, forward != 0);
    if (rejected) continue;
    RouteWeight arrival(elapsed);
    if (index.Cb6IsAccessProhibited(feature, arrival)) { rejected = true; continue; }
    if (prev)
    {
      if (index.Cb6IsRestrictedByHistory(history, feature, unknown)) { rejected = true; continue; }
      IndexGraph::SegmentEdgeListT edges;
      index.GetEdgeList(astar::VertexData<Segment, RouteWeight>{*prev, arrival}, true, true, edges);
      auto edge = std::find_if(edges.begin(), edges.end(), [&](auto const & e) { return e.GetTarget() == real; });
      if (edge == edges.end()) { rejected = true; continue; }
      elapsed += edge->GetWeight().GetWeight();
    }
    else elapsed += graph->CalcSegmentWeight(real, EdgeEstimator::Purpose::Weight).GetWeight();
    if (!std::isfinite(elapsed) || elapsed < 0) { rejected = true; continue; }
    cb6::AppendHistoryFeature(history, feature);
    index.Cb6CompactHistory(history, unknown);
    prev = real; ++steps;
  }
  finish();
  return input.eof() && count == 16 ? 0 : 8;
}
