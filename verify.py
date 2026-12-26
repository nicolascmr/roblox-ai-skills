"""Static checks, then isolated synthetic examples. Run from a reviewed checkout."""
import ast
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent / "skills"
NAMES = {"game-feasibility"} | {"roblox-"+n for n in
    "3d-model animation code cutscene game-health liveops map market-research sfx texture-gen ui vfx".split()}
MODULES = set("__future__ dataclasses datetime json math pathlib re statistics struct sys".split())


def audit():
    assert {p.name for p in ROOT.iterdir()} == NAMES
    for path in ROOT.rglob("*"):
        assert not path.is_symlink(), path
        if path.is_dir():
            continue
        assert path.suffix in {".py", ".md", ".cjs", ".json"}, path
        src = path.read_text()
        if path.suffix == ".py":
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    assert all(a.name in MODULES for a in node.names), path
                if isinstance(node, ast.ImportFrom):
                    assert node.module in MODULES and not node.level, path
                if isinstance(node, ast.Call):
                    call = ast.unparse(node.func).split(".")[-1]
                    assert call not in {"open","exec","eval","__import__","compile_code","write_text",
                                        "write_bytes","unlink","rmdir","rename","replace","mkdir","touch",
                                        "getattr","setattr","globals","locals","breakpoint"}, (path,call)
                    if call in ("read_text","read_bytes","rglob"):
                        assert path.name == "check_ambiguous_calls.py"
        elif path.suffix == ".cjs":
            js = src.replace('require("./sim.cjs")','')
            assert not re.search(r'\b(require|import|Function|eval|fetch|WebSocket|XMLHttpRequest)\b|process\.(?!argv)',js),path
        elif path.suffix == ".md":
            assert path.name == "SKILL.md"
            lines = src.splitlines()
            assert lines[0] == lines[3] == "---" and lines[1] == "name: "+path.parent.name
            assert 0 < len(json.loads(lines[2].removeprefix("description: "))) <= 1024
    print("Static checks OK")


def run(args, data=b"", status=0):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=10)
    assert proc.returncode == status, (args,proc.returncode,proc.stdout[:200],proc.stderr[:200])
    return proc.stdout


def exercise():
    py = [sys.executable,"-IB"]
    for example in sorted(ROOT.glob("*/example.json")):
        name = example.parent.name
        data = json.loads(example.read_text())
        cmd = py+[example.parent/"scripts/check.py"]
        good = json.loads(run(cmd,example.read_bytes()))
        run(cmd,b"{}",2)
        code = 1
        if name == "roblox-game-health":
            assert good["rate"] == .2 and good["wilson95"][0] < .2 < good["wilson95"][1]
            data["cohorts"][1]["returned"] = 51
            code = 2
        elif name == "roblox-map":
            data["obstacles"][0]["center"] = [0,2,2]
        elif name == "roblox-ui":
            data["items"][0]["rect"] = [23,231,80,40]
        elif name == "roblox-sfx":
            data["roles"]["pickup"][1]["loaded"] = False
        elif name == "game-feasibility":
            assert good["score"] == 50
            data["blockers"] = ["critical"]
        elif name == "roblox-animation":
            data["keys"][-1]["angles"][0] = 4
        elif name == "roblox-cutscene":
            data["shots"][1]["start"] = 17
        elif name == "roblox-liveops":
            assert good["purchases"][0]["run"] == 2
            data["rewards"] = [0]
        elif name == "roblox-market-research":
            assert good["hhi"] == 6800
            data["games"][1]["universe"] = "101"
            code = 2
        elif name == "roblox-texture-gen":
            data["assetType"] = "Decal"
        else:
            raise ValueError(name)
        run(cmd,json.dumps(data).encode(),code)
        print(name,"OK")
    with tempfile.TemporaryDirectory() as work:
        cmd = py+[ROOT/"roblox-code/scripts/check_ambiguous_calls.py",work]
        run(cmd,status=2)
        source = Path(work)/"test.luau"
        source.write_text("--[=[\ncomment\n(example)\n]=]\nlocal v = 1\n")
        run(cmd)
        source.write_text("local v = now\n(model :: Model):PivotTo(cf)")
        run(cmd,status=1)
    print("roblox-code OK")
    glb = py+[ROOT/"roblox-3d-model/scripts/glb.py","1"]
    def blob(n):
        info = json.dumps(dict(asset=dict(version="2.0"), accessors=[dict(count=n)],
            meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])])).encode()
        info += b" "*(-len(info)%4)
        return struct.pack("<4sIIII",b"glTF",2,20+len(info),len(info),0x4E4F534A)+info
    assert json.loads(run(glb,blob(3)))["triangles"] == 1
    run(glb,blob(6),1)
    run(glb,b"bad",1)
    print("roblox-3d-model OK")
    preview = ["node",ROOT/"roblox-vfx/scripts/preview.cjs","48","32",".8","135","50"]
    xml = run(preview)
    assert xml == run(preview) and b"NaN" not in xml
    frames = ET.fromstring(xml)
    assert len(frames)==5 and len(frames[0])==50 and len(frames[-1])==2
    run(preview[:2]+["9999"]+preview[3:],status=1)
    print("roblox-vfx OK")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    audit()
    exercise()
