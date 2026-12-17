#pragma once
#include "cb6_direct_fare_policy.hpp"
#include <cstdint>
namespace routing::cb6::direct_fare {
// Lookup must resolve the actual directed segment, including region identity.
// Reverse search changes traversal order, not the legal direction of a key.
template<class Segment, class Lookup>
bool AllowsJoint(Segment first, uint32_t lastPoint, bool outgoing,
                 bool avoidToll, bool avoidMotorway, Lookup const & lookup)
{
  auto point = first.GetPointId(!outgoing);
  if (point == lastPoint) return false;
  bool const increasing = point < lastPoint;
  do {
    auto const evidence = lookup(first);
    if (!Allows(evidence.fare, avoidToll, avoidMotorway,
                evidence.motorway, evidence.legal))
      return false;
    point = increasing ? point + 1 : point - 1;
    if (point != lastPoint) first.Next(increasing);
  } while (point != lastPoint);
  return true;
}
}
