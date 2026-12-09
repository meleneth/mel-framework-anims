import json
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:])
cues = json.loads(source.read_text())
assert 1 <= len(cues) <= 32
lines = ["#pragma once", '#include "program.hpp"', "namespace mel {",
         f"inline constexpr std::array<Cue,{len(cues)}> default_cues{{{{"]
for c in cues:
    name = c["scene"].replace("-", "_")
    lines.append(f' {{Scene::{name},Transition::{c["transition"]},{round(c["seconds"]*1000)}u,{round(c["blend_seconds"]*1000)}u}},')
lines += ["}};", "}"]
target.write_text("\n".join(lines)+"\n")
