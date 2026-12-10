#pragma once
#include "routing/index_graph_loader.hpp"
#include "routing/segment.hpp"
#include <istream>
#include <ostream>
#include <stdexcept>
#include <set>
#include <tuple>
namespace cb6 {
// Requires a fully initialized standard car IndexGraphLoader for MWM 261101.
// Local adjacency only; no route search. Empty history cannot prove via-way legality.
inline void ExtractResidualEdges(routing::IndexGraphLoader & loader, routing::NumMwmId mwm,
                                std::istream & keys, std::ostream & out) {
  auto & graph = loader.GetIndexGraph(mwm);
  uint32_t feature, segment; unsigned forward;
  std::set<std::tuple<uint32_t,uint32_t,unsigned>> seen;
  out << "feature\tsegment\tforward\toutgoing\tneighbor_feature\tneighbor_segment\tneighbor_forward\tneighbor_access\thistory_complete\n";
  while (keys >> feature >> segment >> forward) {
    if (forward > 1 || !seen.emplace(feature,segment,forward).second)
      throw std::runtime_error("invalid residual key");
    if (!graph.IsRoad(feature)) throw std::runtime_error("missing graph road");
    routing::Segment const s(mwm,feature,segment,forward != 0);
    for (bool outgoing : {false,true}) {
      routing::IndexGraph::SegmentEdgeListT edges;
      graph.GetEdgeList(s,outgoing,false,edges); // do not filter toll roads
      for (auto const & edge : edges) {
        auto const & n = edge.GetTarget();
        out << feature << '\t' << segment << '\t' << forward << '\t' << outgoing << '\t'
            << n.GetFeatureId() << '\t' << n.GetSegmentIdx() << '\t' << n.IsForward() << '\t'
            << static_cast<unsigned>(graph.GetAccessType(n)) << "\t0\n";
      }
    }
  }
  if (!keys.eof() || !out) throw std::runtime_error("residual edge IO failure");
}
}
