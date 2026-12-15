from pathlib import Path
import re

# Apply after integrate_warnings.py and exact F19E source restoration.
root = Path("comaps/libs")
router = (root / "routing/index_router.cpp").read_text()
target = root / "map/routing_manager.cpp"
s = target.read_text()
# Copy the authoritative existing table verbatim into the warning translation
# unit; no invented keys, no routing changes.
m = re.search(r'(?m)^[^\n]*\bkCb6OfficialFreeKeys\b[^\n]*(?:=\s*)?\{', router)
assert m, "F19F: existing free table declaration not found"
start = m.start()
brace = router.index("{", m.start())
depth = 1
end = brace + 1
while depth and end < len(router):
    depth += (router[end] == "{") - (router[end] == "}")
    end += 1
assert depth == 0
# Extract only initializer records, independent of the router's private type.
records = re.findall(r'\{\s*"([^"]+)"\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(true|false)\s*\}', router[brace:end])
assert len(records) == 42, f"F19F: expected 42 existing keys, got {len(records)}"
table = "namespace {\nconstexpr routing::cb6::FareKey kCb6F19FLegacyFree[] = {\n"
table += "".join('  {"%s", %s, %s, %s},\n' % row for row in records)
table += "};\n}\n"
anchor = "using namespace routing;"
assert s.count(anchor) == 1
s = s.replace(anchor, table + "\n" + anchor)
old = "routing::cb6::F10Contains(routing::cb6::kF10Free, seg, region))"
new = "(routing::cb6::F10Contains(routing::cb6::kF10Free, seg, region) ||\n                    routing::cb6::F10Contains(kCb6F19FLegacyFree, seg, region)))"
assert s.count(old) == 1
target.write_text(s.replace(old, new))
