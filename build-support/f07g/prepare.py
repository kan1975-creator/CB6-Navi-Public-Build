from pathlib import Path
import sys
root=Path(sys.argv[1]); here=Path(__file__).parent
h=root/'libs/routing/index_router.hpp'; s=h.read_text(); pos=s.index('public:',s.index('class IndexRouter'))+len('public:'); h.write_text(s[:pos]+'\n  int Cb6F07GReplay(NumMwmId id, char const * path);\n'+s[pos:])
p=root/'libs/routing/index_router.cpp'; s=p.read_text(); pos=s.rindex('}  // namespace routing'); p.write_text('#include <fstream>\n#include <iostream>\n'+s[:pos]+(here/'F07G_member.inc').read_text()+'\n'+s[pos:])
