
#include <set>
#include <vector>
#include <tuple>
#include <cassert>
#include <iostream>
struct Segment {
 int map,feature,index; bool forward,real,motorway;
 bool IsForward() const {return forward;} bool IsRealSegment() const {return real;}
 Segment GetReversed() const {auto s=*this;s.forward=!forward;return s;}
 bool operator<(Segment const& s) const {return std::tie(map,feature,index,forward)<std::tie(s.map,s.feature,s.index,s.forward);}
};
Segment Cb6PhysicalRoad(Segment s){return s.IsForward()?s:s.GetReversed();}
struct RoutingOptions {enum class Option {Motorway}; bool yes; bool Has(Option)const{return yes;}};
struct Starter {RoutingOptions GetRoutingOptions(Segment s) const{return {s.motorway};}} starter;
int main(){
    auto motorwayFootprint = [&](auto const & path, bool & repeated) {
      std::set<Segment> physical;
      for (auto seg : path)
      {
        // Fake endpoint fragments are not full traversals of a road segment.
        if (!seg.IsRealSegment() ||
            !starter.GetRoutingOptions(seg).Has(RoutingOptions::Option::Motorway)) continue;
        if (!physical.insert(Cb6PhysicalRoad(seg)).second) repeated = true;
      }
      return physical;
    };
    auto hasMotorwayRepeat = [&](auto const & path) {
      bool repeated = false;
      motorwayFootprint(path, repeated);
      return repeated;
    };
    auto const blockPrior = [&](auto const & path, Segment const & shared) {
      bool repeated = false;
      auto blocked = motorwayFootprint(path, repeated);
      if (shared.IsRealSegment()) blocked.erase(Cb6PhysicalRoad(shared));
      return blocked;
    };

Segment x{0,101,2,true,true,true}, y{0,101,3,true,true,true}, z{1,101,2,true,true,true};
Segment local{0,99,1,true,true,false}, fake{x}; fake.real=false;
assert(!hasMotorwayRepeat(std::vector<Segment>{x,y,z}));
assert(hasMotorwayRepeat(std::vector<Segment>{x,y,x.GetReversed()}));
assert(hasMotorwayRepeat(std::vector<Segment>{x,y,x}));
assert(!hasMotorwayRepeat(std::vector<Segment>{local,local.GetReversed(),fake,x}));
auto b=blockPrior(std::vector<Segment>{x,y,z,local},y);
assert(b.size()==2 && b.count(Cb6PhysicalRoad(x)) && b.count(Cb6PhysicalRoad(z)) && !b.count(Cb6PhysicalRoad(y)));
std::cout<<"PASS F19L actual footprint/anchor code: through path; both repeat directions; distinct MWM; local/fake; shared anchor\n";
}
