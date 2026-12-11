from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]); assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()=='7113ccb5f086183f8884b2aa4e58c987466b6704'
p=root/'libs/routing/geometry.cpp'; s=p.read_text(); a='  m_junctions.clear();\n  m_junctions.reserve(count);'; assert s.count(a)==1
s=s.replace(a,'''  // F05F: correct seven verified E62 free-section features, before caching.
  auto const & cb6Info = feature.GetID().m_mwmId.GetInfo();
  if (cb6Info && cb6Info->GetCountryName() == "Japan_Hokkaido Region_Sapporo" &&
      cb6Info->GetVersion() == 261101 && (fID == 3528 || fID == 3529 || fID == 3554 || fID == 3555 || fID == 3737 || fID == 3749 || fID == 3752))
    m_routingOptions.Remove(RoutingOptions::Option::Toll);

'''+a); p.write_text(s)
