from pathlib import Path

# Run after the F19E source restoration and fare header installation.
p = Path("comaps/libs/map/routing_manager.cpp")
s = p.read_text()
include = '#include "routing/index_router.hpp"'
old = '    auto const currentType = ChooseMainRoutingOption(segments[i].GetRoadTypes(), isCarRouter);'
new = '''    auto currentType = ChooseMainRoutingOption(segments[i].GetRoadTypes(), isCarRouter);
    auto const & seg = segments[i].GetSegment();
    if (isCarRouter && seg.IsRealSegment())
    {
      auto const mwm = getMwmIdFn(seg.GetMwmId());
      if (mwm.IsAlive() && mwm.GetInfo() && mwm.GetInfo()->GetVersion() == 261101)
      {
        auto const region = mwm.GetInfo()->GetCountryName();
        if (region.find("Japan_Hokkaido Region_") == 0)
        {
          if (routing::cb6::F10Contains(routing::cb6::kF10Paid, seg, region))
            currentType = RoutingOptions::Option::Toll;
          else if (currentType == RoutingOptions::Option::Toll &&
                   routing::cb6::F10Contains(routing::cb6::kF10Free, seg, region))
            currentType = RoutingOptions::Option::Usual;
        }
      }
    }'''
assert s.count(include) == 1
assert s.count(old) == 1
s = s.replace(include, include + '\n#include "routing/cb6_f10_fare.hpp"')
p.write_text(s.replace(old, new))
