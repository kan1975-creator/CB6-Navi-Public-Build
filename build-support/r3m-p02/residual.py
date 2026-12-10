"""Apply the inherited seven edits and the residual display-only edits atomically."""
from pathlib import Path
import sys
from apply import edit

EDITS = [
('  double const oldAzimut = GetDrawableAzimut();\n\n  m2::RectD const rect', '  double const oldAzimut = GetDrawableAzimut();\n  double const oldDirection = m_direction;\n  bool const wasHoldingStationaryFix = m_holdingStationaryFix;\n\n  m2::RectD const rect'),
('  if (m_isPositionAssigned && (!AlmostCurrentPosition(oldPos) || !AlmostCurrentAzimut(oldAzimut)))', '''  // Compare camera direction with its own previous value, not the arrow angle.
  // Route direction and arrow direction can differ even while parked.
  bool const resumed = wasHoldingStationaryFix && !m_holdingStationaryFix;
  bool const cameraChanged = !AlmostCurrentAzimut(oldDirection);
  bool const arrowChanged = !AlmostEqualAbs(oldAzimut, m_arrowDirection, 1e-3);
  if (m_isPositionAssigned && !m_holdingStationaryFix &&
      (resumed || !AlmostCurrentPosition(oldPos) || cameraChanged || arrowChanged))'''),
('      SetRouteDirection(info.m_bearing);', '      if (info.HasBearing())\n        SetRouteDirection(info.m_bearing);'),
]

def residual(s):
    for old,new in EDITS:
        if s.count(old)!=1:
            raise ValueError('Residual anchor mismatch: '+old[:100])
        s=s.replace(old,new,1)
    return s

def main(root):
    changes=edit(root)
    p=root/'libs/drape_frontend/my_position_controller.cpp'
    changes[p]=residual(changes[p])
    for p,s in changes.items(): p.write_text(s)
    print('Applied inherited and residual edits to',len(changes),'files')
if __name__=='__main__': main(Path(sys.argv[1]))
