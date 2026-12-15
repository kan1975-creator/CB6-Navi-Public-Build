from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()
anchor = '''    if (accepted && fallbackAvailable && fallback.m_distance < routingResult.m_distance && result == RouterResultCode::NoError)
    {
      LOG(LINFO, ("F09Q ordinary route wins native weight comparison"));
      routingResult = std::move(fallback);
    }
    else if (!accepted && (result == RouterResultCode::NoError || result == RouterResultCode::RouteNotFound))'''
replacement = '''    // Explicit mode 1 prioritizes a validated certified free-highway candidate.
    // Ordinary fallback is permitted only when no certified candidate exists.
    if (accepted && result == RouterResultCode::NoError)
    {
      LOG(LINFO, ("F19C certified route retained in explicit mode 1"));
    }
    else if (!accepted && (result == RouterResultCode::NoError || result == RouterResultCode::RouteNotFound))'''
if s.count(anchor) != 1:
    raise SystemExit("F19C exact source anchor mismatch")
p.write_text(s.replace(anchor, replacement))
