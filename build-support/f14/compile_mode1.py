"""Prepare F14 ARM64 compile helper from verified F11, inject explicit CMake-equivalent flag.
The product source is not modified for compilation. Verify real shell trace.
"""
import argparse
import re
import shlex
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("command",choices=["prepare","verify"])
p.add_argument("source",type=Path)
p.add_argument("output",type=Path)
args=p.parse_args()
flag="-DCB6_F13_PRODUCT_ROUTE_READY=1"
if args.command=="prepare":
    source=args.source.read_text()
    assert "clang++" in source and flag not in source, "unexpected inherited compiler helper"
    assert "CB6_F06Y_ISOLATED_ROUTE_TEST" not in source,"isolated test define in ARM helper"
    # Add a compiler argument, not a preprocessor directive in the product source.
    # Prefer the actual unique compile-only flag; use unique C++ standard flag
    # if the helper also uses unrelated shell '-c' commands.
    hits=list(re.finditer(r"(?<!\S)-c(?=\s|\\)",source))
    if len(hits)!=1:
        hits=list(re.finditer(r"(?<!\S)-std=c\+\+\d+(?=\s|\\)",source))
    if len(hits)!=1:
        print(source,flush=True)
        raise RuntimeError("cannot unambiguously identify inherited compile argument")
    hit=hits[0]
    candidate=source[:hit.start()]+flag+" "+source[hit.start():]
    assert candidate.replace(flag+" ","",1)==source
    args.output.write_text(candidate)
    print("F14 compiler flag added beside",hit.group(0),flush=True)
else:
    lines=args.source.read_text().splitlines()
    commands=[]
    for line in lines:
        if "clang++" not in line or flag not in line or "index_router.cpp" not in line: continue
        if not line.lstrip().startswith("+"): continue
        try:
            tokens=shlex.split(line.lstrip("+ "))
        except ValueError:
            continue
        if not tokens or "clang++" not in tokens[0]: continue
        if flag in tokens and any(t.endswith("/index_router.cpp") or t=="libs/routing/index_router.cpp" for t in tokens):
            assert not any(t.startswith("-DCB6_F06Y_ISOLATED_ROUTE_TEST") for t in tokens)
            assert "28.2.13676358" in tokens[0],tokens[0]
            commands.append(line)
    assert len(commands)==1,("expected exactly one actual opt-in ARM64 compilation",commands)
    args.output.write_text(commands[0]+"\n")
    print("F14 actual Android opt-in compiler invocation PASS",flush=True)
