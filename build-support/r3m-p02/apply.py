"""Apply after all R3M overlays, to a disposable source tree only."""
from pathlib import Path
import sys

def edit(root):
    changes={}
    def replace(path,old,new):
        p=root/path
        s=changes.get(p,p.read_text())
        if s.count(old)!=1: raise ValueError(f'anchor mismatch: {path}: {old[:80]}')
        changes[p]=s.replace(old,new,1)
    c='libs/drape_frontend/my_position_controller.cpp'
    replace(c,'double constexpr kStationarySpeedMps = 0.5;', 'double constexpr kStationarySpeedMps = 0.5;\ndouble constexpr kResumeSpeedMps = 1.0;')
    replace(c,'''  bool const slow = info.HasSpeed() ? info.m_speed <= kStationarySpeedMps : insideDriftRadius;
  m_holdingStationaryFix = freshAnchor && slow &&
                           (insideDriftRadius || (m_holdingStationaryFix && info.HasSpeed()));''','''  bool const slow = info.HasSpeed() ? info.m_speed <= (m_holdingStationaryFix ? kResumeSpeedMps : kStationarySpeedMps)
                                    : insideDriftRadius;
  m_holdingStationaryFix = freshAnchor && slow &&
                           (info.HasSpeed() || insideDriftRadius);''')
    h='libs/map/routing_manager.hpp'
    replace(h,'  location::GpsInfo m_previousFreeDriveFix;','  location::GpsInfo m_previousFreeDriveFix;\n  location::GpsInfo m_previousFreeDriveDisplayFix;\n  bool m_freeDriveStopped = false;')
    r='libs/map/routing_manager.cpp'
    replace(r,'''  if (!freeDrive || !info.IsValid() || !recent || !reliable || (info.HasSpeed() && info.m_speed <= 0.5))
  {
    m_previousFreeDriveRoad = {};
    return info;
  }''','''  if (!freeDrive || !info.IsValid() || !recent || !reliable)
  {
    m_previousFreeDriveRoad = {};
    m_previousFreeDriveDisplayFix = {};
    m_freeDriveStopped = false;
    return info;
  }
  if (info.HasSpeed())
    m_freeDriveStopped = info.m_speed <= (m_freeDriveStopped ? 1.0 : 0.5);
  else
    m_freeDriveStopped = m_freeDriveStopped &&
        mercator::DistanceOnEarth(mercator::FromLatLon(previous.m_latitude, previous.m_longitude),
                                  mercator::FromLatLon(info.m_latitude, info.m_longitude)) <= 3.0;
  if (m_freeDriveStopped)
  {
    auto displayFix = info;
    if (m_previousFreeDriveDisplayFix.IsValid())
    {
      displayFix.m_latitude = m_previousFreeDriveDisplayFix.m_latitude;
      displayFix.m_longitude = m_previousFreeDriveDisplayFix.m_longitude;
    }
    m_previousFreeDriveDisplayFix = displayFix;
    return displayFix;
  }''')
    replace(r,'''    m_previousFreeDriveRoad = {};
    return info;
  }

  if (!m_freeDriveCarModel)''','''    m_previousFreeDriveRoad = {};
    m_previousFreeDriveDisplayFix = info;
    return info;
  }

  if (!m_freeDriveCarModel)''')
    replace(r,'''  return displayFix;
}

RouterType RoutingManager::GetBestRouter''','''  m_previousFreeDriveDisplayFix = displayFix;
  return displayFix;
}

RouterType RoutingManager::GetBestRouter''')
    # Keep extrapolation disabled for the low-speed transition band.
    replace('libs/map/extrapolation/extrapolator.cpp','m_lastGpsInfo.m_speed <= 0.5','m_lastGpsInfo.m_speed <= 1.0')
    return changes
if __name__=='__main__':
    root=Path(sys.argv[1]); changes=edit(root)
    for p,s in changes.items(): p.write_text(s)
    print('Applied',len(changes),'files')
