"""F16 repair of device-observed candidate deadline starvation.
The source snapshot is immutable F14; only the newly failed router code changes.
No tariff keys, map assets, old tests, or APK generation.
"""
from pathlib import Path
import hashlib,json,sys,zipfile
root=Path('comaps');out=Path('out');out.mkdir(exist_ok=True)
phase=sys.argv[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
p=root/'libs/routing/index_router.cpp'
if phase=='prepare':
    with zipfile.ZipFile('f14/F14_PRODUCT_MODE1_SOURCE_CANDIDATE.zip') as z:
        m=json.loads(z.read('F14_SOURCE_MANIFEST.json'))
        assert m['base']=='7113ccb5f086183f8884b2aa4e58c987466b6704'
        for row in m['files']:
            rel=row['path']
            if not rel.startswith('libs/routing/'):continue
            f=root/rel
            if row.get('delete'):
                if f.exists():f.unlink()
                continue
            b=z.read(rel);assert sha(b)==row['sha256'],rel
            f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    raw=p.read_bytes()
    assert sha(raw)=='3ac7e8eee3fbbbda2eb8c252cb1135d7c67b3ab92c4790343c35742e793a4e9f'
    s=raw.decode()
    s=one(s,'    base::Timer cb6SearchTimer;\n    auto const searchStart = std::chrono::steady_clock::now();',
          '    // F16: do not charge native seed generation to the candidate search.\n    auto phaseDeadline = std::chrono::steady_clock::time_point::max();')
    s=one(s,'return cb6SearchTimer.ElapsedMilliseconds() >= 3000;',
          'return std::chrono::steady_clock::now() >= phaseDeadline;')
    s=one(s,'cb6SearchTimer.ElapsedMilliseconds() >= 3000;',
          'std::chrono::steady_clock::now() >= phaseDeadline;')
    s=one(s,'    auto const ordinaryStatus = fallbackAvailable ? Algo::Result::OK :\n        Cb6FindHistoryPaths(starter, delegate.GetCancellable(), ordinarySeed.m_path, member, emit, false,\n                            searchStart + std::chrono::milliseconds(1500));',
          '    phaseDeadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(1500);\n    auto const ordinaryStatus = fallbackAvailable ? Algo::Result::OK :\n        Cb6FindHistoryPaths(starter, delegate.GetCancellable(), ordinarySeed.m_path, member, emit, false, phaseDeadline);')
    s=one(s,'    auto const status = Cb6FindHistoryPaths(starter, delegate.GetCancellable(), seed.m_path, member, emit, true, searchStart + std::chrono::milliseconds(3000));',
          '    phaseDeadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(3000);\n    LOG(LINFO, ("F16 certified candidate phase: fresh 3000ms budget"));\n    auto const status = Cb6FindHistoryPaths(starter, delegate.GetCancellable(), seed.m_path, member, emit, true, phaseDeadline);')
    assert 'searchStart +' not in s and 'cb6SearchTimer' not in s
    assert 'CB6 F11 rejected a certified paid endpoint or reconstructed segment' in s
    assert 'SCOPE_GUARD(cb6ProductModeRestore' in s
    p.write_text(s)
    (out/'index_router.cpp').write_text(s)
    import difflib
    (out/'F16_deadline_fix.patch').write_text(''.join(difflib.unified_diff(raw.decode().splitlines(True),s.splitlines(True),fromfile='a/libs/routing/index_router.cpp',tofile='b/libs/routing/index_router.cpp')))
    (out/'F16_SOURCE_RESULT.json').write_text(json.dumps({'prior_artifact':16752542197,'changed_translation_unit':'libs/routing/index_router.cpp','before_sha256':sha(raw),'after_sha256':sha(s.encode()),'ordinary_candidate_budget_ms':1500,'certified_candidate_budget_ms':3000,'candidate_deadline_starts_after_native_seed':True},indent=2)+'\n')
    print('F16 FIX APPLIED',sha(s.encode()),flush=True)
elif phase=='host':
    # Simulate the exact slow-device pre-search condition; test-only injection
    # is never delivered in the production source or compiled ARM64 object.
    s=p.read_text();assert 'F16 certified candidate phase' in s
    s=one(s,'    phaseDeadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(1500);',
          '    LOG(LINFO, ("F16 TEST pre-candidate artificial 3500ms delay"));\n    std::this_thread::sleep_for(std::chrono::milliseconds(3500));\n    phaseDeadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(1500);')
    p.write_text('#include <thread>\n'+s)
    s=Path('deliver/F11_real_mwm.cpp').read_text()
    a=s.index('  bool success=true;')
    # Coarsened public-area coordinates: do not publish device GPS coordinates.
    # New cross-region corridor case, not a repeat of local F11 PASS cases.
    s=s[:a]+r'''
  auto from=mercator::FromLatLon(43.12,141.36);
  auto to=mercator::FromLatLon(43.93,141.67);
  auto result=run("F16_cold_cross_region",from,to,1,true,false);
  bool ok=result.valid && !result.forbidden && result.paid==0 && result.free>0;
  std::cout<<"F16 CROSS REGION actual free="<<result.free<<" paid="<<result.paid<<" forbidden="<<result.forbidden<<" ETA="<<result.eta<<" pass="<<ok<<std::endl;
  return ok?0:17;
}
'''
    Path('F16_cross_region.cpp').write_text(s)
    (out/'F16_cross_region.cpp').write_text(s)
else:raise SystemExit('bad phase')
