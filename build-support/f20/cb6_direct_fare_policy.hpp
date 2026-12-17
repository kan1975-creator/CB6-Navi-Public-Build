#pragma once
#include <cstdint>
namespace routing::cb6::direct_fare {
enum class Fare : uint8_t { Missing, Ordinary, Free, Paid, Unknown, Conflict };
struct Evidence {
  Fare official = Fare::Missing;
  Fare indexed = Fare::Missing;
  bool versionMatches = false;
  bool chargeable = false;
};
constexpr Fare Resolve(Evidence const & e) {
  if (!e.versionMatches || e.official == Fare::Conflict)
    return Fare::Unknown;
  if (e.official == Fare::Free || e.official == Fare::Paid)
    return e.official;
  if (e.official != Fare::Missing)
    return Fare::Unknown;
  if (e.indexed == Fare::Paid)
    return Fare::Paid;
  if (e.indexed == Fare::Ordinary && !e.chargeable)
    return Fare::Ordinary;
  // Historical free membership is not independently certified.
  return Fare::Unknown;
}
constexpr bool Allows(Evidence const & e, bool avoidToll, bool avoidMotorway,
                      bool motorway, bool legal) {
  if (!legal || (avoidMotorway && motorway)) return false;
  if (!avoidToll) return true;
  auto const fare = Resolve(e);
  return fare == Fare::Ordinary || fare == Fare::Free;
}
static_assert(Allows({Fare::Free,Fare::Paid,true,true},true,false,true,true));
static_assert(!Allows({Fare::Conflict,Fare::Free,true,true},true,false,true,true));
static_assert(!Allows({Fare::Missing,Fare::Free,true,true},true,false,true,true));
static_assert(!Allows({Fare::Free,Fare::Paid,false,true},true,false,true,true));
static_assert(!Allows({Fare::Free,Fare::Paid,true,true},true,true,true,true));
static_assert(!Allows({Fare::Free,Fare::Paid,true,true},true,false,true,false));
static_assert(Allows({Fare::Missing,Fare::Ordinary,true,false},true,false,false,true));
static_assert(Allows({},false,false,true,true));
}
