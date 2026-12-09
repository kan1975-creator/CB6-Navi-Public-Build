"""Compile only the native production translation units affected by R3L."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

wanted = {"index_router.cpp", "index_graph_loader.cpp", "single_vehicle_world_graph.cpp", "routing_options.cpp"}
for entry in json.loads(Path(sys.argv[1]).read_text()):
    path = Path(entry["file"])
    if path.parent.name == "routing" and path.name in wanted:
        print("Compiling", path.name, flush=True)
        subprocess.run(shlex.split(entry["command"]), cwd=entry["directory"], check=True)
        wanted.remove(path.name)
if wanted:
    raise ValueError(f"Missing compile commands: {wanted}")
