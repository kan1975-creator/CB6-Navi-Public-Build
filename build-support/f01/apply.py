"""Run after P03, before compilation. No route-time callback mutation."""
from pathlib import Path
import sys, subprocess
root=Path(sys.argv[1]).resolve()
assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()=='7113ccb5f086183f8884b2aa4e58c987466b6704'
p=root/'libs/routing/index_router.cpp'; s=p.read_text()
a='m_cb6CActive = m_vehicleType == VehicleType::Car && !m_cb6EdgeFilter &&\n                   RoutingOptions::LoadOptionsFromSettings(m_vehicleType).Has(RoutingOptions::Toll);'
assert s.count(a)==1
s=s.replace(a,'m_cb6CActive = false;',1)
for signature in ['bool IndexRouter::SetCb6VersionedTollIndex(', 'bool IndexRouter::SetCb6VersionedTollPolicy(', 'bool IndexRouter::SetCb6StrictTollPolicy(']:
 assert s.count(signature)==1,signature
 pos=s.index('{',s.index(signature))+1
 s=s[:pos]+'\n  return false;  // F01: reject legacy toll registration before mutation.\n'+s[pos:]
# Suppress legacy callbacks at their consumers without writing shared callback state.
a='m_vehicleType == VehicleType::Car ? m_cb6EdgeFilter : IndexGraph::Cb6EdgeFilter{}, m_cb6CActive'
assert s.count(a)==1
s=s.replace(a,'IndexGraph::Cb6EdgeFilter{}, false')
for a in ['if (m_cb6RouteValidator && !m_cb6RouteValidator(segments, *starter))','if (m_cb6RouteValidator && !m_cb6RouteValidator(result.m_path, starter))']:
 assert s.count(a)==1,a
 s=s.replace(a,a.replace('if (','if (false && ',1))
q=root/'libs/routing/routing_options.cpp'; t=q.read_text(); a='  if (type == VehicleType::Car)\n  {\n    mode |= Toll;\n    mode &= ~static_cast<uint32_t>(Motorway);\n  }\n'; assert t.count(a)==1
assets=root/'android/app/src/main/assets'; paths=[assets/('cb6_r3l_'+r+'.bin') for r in ('East','North','West','Sapporo')]; assert all(x.is_file() for x in paths)
p.write_text(s); q.write_text(t.replace(a,'')); [x.unlink() for x in paths]
print('F01 source anchors matched; four staged assets removed')
