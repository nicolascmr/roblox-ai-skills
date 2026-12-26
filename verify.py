"""Static checks, then isolated synthetic examples. Run from a reviewed checkout."""

import ast
import json
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "skills"
NAMES = {"game-feasibility"} | {
    "roblox-" + n
    for n in "3d-model animation code cutscene game-health liveops map market-research sfx texture-gen ui vfx".split()
}
MODULES = set(
    "__future__ dataclasses datetime json math pathlib re statistics struct sys random html itertools collections zlib".split()
)
EXTRA = {
    "build_blender.py": {"tempfile", "bpy", "mathutils"},
    "measure.py": {"numpy"},
    "nineslice.py": {"PIL"},
}


def audit():
    assert {p.name for p in ROOT.iterdir()} == NAMES
    for name in NAMES:
        assert (ROOT / name / "SKILL.md").is_file() and (
            ROOT / name / "example.json"
        ).is_file()
    for path in ROOT.rglob("*"):
        assert not path.is_symlink(), path
        if path.is_dir():
            continue
        assert path.suffix in {
            ".py",
            ".md",
            ".cjs",
            ".js",
            ".json",
            ".css",
            ".html",
            ".luau",
        }, path
        src = path.read_text()
        if path.suffix == ".py":
            modules = MODULES | EXTRA.get(path.name, set())
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    assert all(a.name in modules for a in node.names), path
                if isinstance(node, ast.ImportFrom):
                    assert node.module in modules and not node.level, path
                if isinstance(node, ast.Call):
                    call = ast.unparse(node.func).split(".")[-1]
                    if ast.unparse(node.func) == "re.compile":
                        continue
                    assert call not in {
                        "exec",
                        "eval",
                        "__import__",
                        "compile",
                        "write_text",
                        "write_bytes",
                        "unlink",
                        "rmdir",
                        "rename",
                        "replace",
                        "mkdir",
                        "touch",
                        "getattr",
                        "setattr",
                        "globals",
                        "locals",
                        "breakpoint",
                    }, (path, call)
                    if call in ("read_text", "read_bytes", "rglob"):
                        assert (
                            path.name == "check_ambiguous_calls.py"
                            or path == ROOT / "roblox-code/scripts/check.py"
                        )
                    if call in ("open", "mkdtemp", "gltf"):
                        assert path.name == "build_blender.py"
                        if call == "open":
                            assert ast.literal_eval(node.args[0]) == "x"
                            assert ast.unparse(node.func).startswith(
                                "dest.with_suffix("
                            )
        elif path.suffix in (".cjs", ".js"):
            js = src.replace('require("./sim.js")', "").replace(
                'require("./recipe.js")', ""
            )
            assert not re.search(
                r"\b(require|import|Function|eval|fetch|WebSocket|XMLHttpRequest|innerHTML|postMessage|sendBeacon|localStorage)\b|process\.(?!argv|stdin|exit)",
                js,
            ), path
            run(["node", "--check", path])
        elif path.suffix == ".luau":
            assert path.parent.name == "references" and src.startswith("--!strict")
            assert not re.search(
                r"\b(require|loadstring|GetService|Destroy|ClearAllChildren|HttpService|FireServer|InvokeServer|DataStoreService|Instance\.new)\b",
                src,
            ), path
        elif path.suffix in (".css", ".html"):
            assert not re.search(
                r"(?i)https?:|@import|url\(|javascript:|<iframe|<form", src
            )
            if path.suffix == ".html":
                assert "default-src 'none'" in src and "connect-src 'none'" in src
                for ref in re.findall(r'(?:src|href)="([^"]+)"', src):
                    assert (path.parent / ref).resolve().is_relative_to(path.parent)
                    assert (path.parent / ref).is_file()
        elif path.suffix == ".md":
            if path.name != "SKILL.md":
                assert path.parent.name == "references"
                continue
            lines = src.splitlines()
            assert (
                lines[0] == lines[3] == "---"
                and lines[1] == "name: " + path.parent.name
            )
            assert 0 < len(json.loads(lines[2].removeprefix("description: "))) <= 1024
            assert len(src) < 1100 and (path.parent / "references/guide.md").exists()
        elif path.suffix == ".json":
            json.loads(src)
    print("Static checks OK")


def run(args, data=b"", status=0):
    proc = subprocess.run(args, input=data, capture_output=True, timeout=10)
    assert proc.returncode == status, (
        args,
        proc.returncode,
        proc.stdout[:200],
        proc.stderr[:200],
    )
    return proc.stdout


def exercise():
    py = [sys.executable, "-IB"]
    for example in sorted(ROOT.glob("*/example.json")):
        if example.parent.name in {"roblox-vfx", "roblox-3d-model"}:
            continue
        name = example.parent.name
        data = json.loads(example.read_text())
        cmd = py + [example.parent / "scripts/check.py"]
        good = json.loads(run(cmd, example.read_bytes()))
        run(cmd, b"{}", 2)
        code = 1
        if name == "roblox-code":
            data["model"]["className"] = "MeshPart"
        elif name == "roblox-game-health":
            assert (
                good["rate"] == 0.2 and good["wilson95"][0] < 0.2 < good["wilson95"][1]
            )
            data["cohorts"][1]["returned"] = 51
            code = 2
        elif name == "roblox-map":
            data["obstacles"][0]["center"] = [0, 2, 2]
        elif name == "roblox-ui":
            data["items"][0]["rect"] = [23, 231, 80, 40]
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
            data["rewards"] = [0, 0, 0]
        elif name == "roblox-market-research":
            assert good["hhi"] == 6800
            data["games"][1]["universe"] = "101"
            code = 2
        elif name == "roblox-texture-gen":
            data["assetType"] = "Decal"
        else:
            raise ValueError(name)
        run(cmd, json.dumps(data).encode(), code)
        print(name, "OK")
    with tempfile.TemporaryDirectory() as work:
        cmd = py + [ROOT / "roblox-code/scripts/check_ambiguous_calls.py", work]
        run(cmd, status=2)
        source = Path(work) / "test.luau"
        source.write_text("--[=[\ncomment\n(example)\n]=]\nlocal v = 1\n")
        run(cmd)
        source.write_text("local v = now\n(model :: Model):PivotTo(cf)")
        run(cmd, status=1)
        scan = py + [ROOT / "roblox-code/scripts/check.py", "--scan", work]
        (Path(work) / "one.model.json").write_text(
            '{"className":"Frame","properties":{"Position":[0,0]}}'
        )
        assert json.loads(run(scan, b"{}"))["checked"] == 2
        run(scan, b'{"strict":true}', 1)
        (Path(work) / "one.model.json").write_text(
            '{"className":"Part","properties":{"Position":[0,0,0]}}'
        )
        run(scan, b"{}", 1)
    print("roblox-code scans OK")
    glb = py + [ROOT / "roblox-3d-model/scripts/glb.py", "1"]

    def blob(n):
        info = json.dumps(
            dict(
                asset=dict(version="2.0"),
                accessors=[dict(count=n)],
                meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],
            )
        ).encode()
        info += b" " * (-len(info) % 4)
        return (
            struct.pack("<4sIIII", b"glTF", 2, 20 + len(info), len(info), 0x4E4F534A)
            + info
        )

    assert json.loads(run(glb, blob(3)))["triangles"] == 1
    run(glb, blob(6), 1)
    run(glb, b"bad", 1)
    print("roblox-3d-model OK")
    preview = [
        "node",
        ROOT / "roblox-vfx/scripts/preview.cjs",
        "48",
        "32",
        ".8",
        "135",
        "50",
    ]
    xml = run(preview)
    assert xml == run(preview) and b"NaN" not in xml
    frames = ET.fromstring(xml)
    assert len(frames) == 5 and len(frames[0]) == 50 and len(frames[-1]) == 2
    run(preview[:2] + ["9999"] + preview[3:], status=1)
    print("roblox-vfx OK")


def regressions():
    py = [sys.executable, "-IB"]

    def load(name):
        return json.loads(
            (
                ROOT
                / ("roblox-" + name if name != "game-feasibility" else name)
                / "example.json"
            ).read_text()
        )

    def evaluate(name, d, status=0, mode=None):
        directory = "roblox-" + name if name != "game-feasibility" else name
        cmd = py + [ROOT / directory / "scripts/check.py"]
        if mode:
            cmd.append(mode)
        out = run(cmd, json.dumps(d).encode(), status)
        if mode == "--svg":
            return ET.fromstring(out)
        return out if mode or status == 2 else json.loads(out)

    d = load("ui")
    d["items"][1]["TextFits"] = False
    assert "text overflow" in str(evaluate("ui", d, 1))
    d = load("ui")
    d["items"][0]["TextBounds"] = [650, 70]
    assert "text overflow" in str(evaluate("ui", d, 1))
    d["items"][0].update(
        name="<script>", bound=False, icon=True, background=True, active=True
    )
    d.update(modal=True, expected=["message"])
    out = evaluate("ui", d, 1)
    assert len(out["issues"]) == 5
    assert not list(
        evaluate("ui", d, 1, "--svg").iter("{http://www.w3.org/2000/svg}script")
    )
    d = load("ui")
    d["groups"] = [dict(name="nav", center="xy", maxGap=10)]
    for item in d["items"]:
        item["group"] = "nav"
    assert "fragmented" in str(evaluate("ui", d, 1))
    d = load("map")
    d.update(
        path=[[-20, 2, 0, 0], [20, 2, 0, 0]],
        obstacles=[dict(center=[0, 2, 0], size=[1, 4, 5], yaw=0)],
        rays=[{"from": [-3, 2, 0], "to": [3, 2, 0], "clear": False}],
    )
    out = evaluate("map", d, 1)
    assert out["issues"][0][2] == "crossing" and abs(out["rays"][0][0] - 2.5) < 0.001
    evaluate("map", d, 1, "--svg")
    d["path"] = [[-20, 2, 12, 0], [20, 2, 12, 135]]
    evaluate("map", d)
    d.update(
        path=[[0, 0, 0, -90], [0, 0, 0, 90]],
        size=[1, 1, 10],
        padding=0,
        obstacles=[dict(center=[0, 0, 4], size=[0.1, 0.1, 0.1], yaw=30)],
        rays=[],
    )
    evaluate("map", d, 1)
    d = load("game-health")
    d["cohorts"].append(dict(day="2099-01-03", eligible=100, returned=0))
    evaluate("game-health", d, 2)
    d["cohorts"][-1]["day"] = "2026-01-12"
    out = evaluate("game-health", d)
    assert (
        out["rate"] == 0.2
        and len(out["excluded"]) == 1
        and out["largestLoss"] == "secondSession"
    )
    assert out["economy"]["quartiles"] == [0, 30, 30]
    d = load("game-feasibility")
    d.update(scores=dict.fromkeys(d["scores"], 10), blockers=["no_early_win"])
    assert evaluate("game-feasibility", d, 1)["score"] == 55
    d["blockers"] = ["other"]
    assert evaluate("game-feasibility", d, 1)["score"] is None
    d["evidence"]["depth"] = ""
    evaluate("game-feasibility", d, 2)
    d = load("liveops")
    a = evaluate("liveops", d)
    assert a == evaluate("liveops", d) and len(a["strategies"]) == 2
    d.update(events=["goal", "goal"], catalog={})
    assert len(evaluate("liveops", d, 1)["issues"]) >= 3
    d = load("sfx")
    assert b"rbxassetid://100" in evaluate("sfx", d, mode="--luau")
    d["roles"]["pickup"][0]["seconds"] = 0.001
    assert "too short" in str(evaluate("sfx", d, 1))
    d = load("animation")
    evaluate("animation", d, mode="--svg")
    d.update(
        keys=[
            dict(t=0, angles=[0, 0]),
            dict(t=0.5, angles=[10, 10]),
            dict(t=1, angles=[0, 0]),
        ]
    )
    assert "velocity seam" in str(evaluate("animation", d, 1))
    d = load("cutscene")
    evaluate("cutscene", d, mode="--svg")
    d["shots"][0]["actors"][0]["yaw"] = 180
    assert "facing" in str(evaluate("cutscene", d, 1))
    d = load("market-research")
    assert evaluate("market-research", d)["matchedDelta"] == 16
    d = load("texture-gen")
    d["id"] = "IMAGEID_900"
    evaluate("texture-gen", d, 1)
    d = load("code")
    d["config"] = {"a": 'x\\";return{}'}
    assert b'\\"' in evaluate("code", d, mode="--luau")
    d["sources"][0]["source"] = 'Instance.new("RemoteEvent")'
    assert len(evaluate("code", d, 1)["issues"]) == 2
    v = ROOT / "roblox-vfx"
    cmd = ["node", v / "scripts/check.cjs"]
    data = (v / "example.json").read_bytes()
    result = json.loads(run(cmd, data))
    assert result["bound"] == 98 and result["simulated"] == 98
    assert b"--!strict" in run(cmd + ["--luau"], data)
    d = json.loads(data)
    d["emitters"][0]["color"][0][1] = "<img>"
    run(cmd, json.dumps(d).encode(), 2)
    tree = json.loads((v / "tree.json").read_text())
    inspect = py + [v / "scripts/tree.py"]
    run(inspect, json.dumps(tree).encode())
    tree["instances"][0]["class"] = "Part"
    run(inspect, json.dumps(tree).encode(), 1)
    for shape in ("flash", "beam", "smoke", "ring"):
        assert run(py + [v / "scripts/flipbook.py", shape, "32", "2"]).startswith(
            b"\x89PNG"
        )
    if "--extras" in sys.argv:
        assert run(
            py
            + [ROOT / "roblox-ui/scripts/nineslice.py", "12", "2", "103249", "48D7BE"]
        ).startswith(b"\x89PNG")
        body = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
        data = dict(
            asset=dict(version="2.0"),
            buffers=[dict(byteLength=36)],
            bufferViews=[dict(buffer=0, byteLength=36)],
            accessors=[dict(count=3, type="VEC3", componentType=5126, bufferView=0)],
            scenes=[dict(nodes=[0, 1])],
            nodes=[dict(mesh=0), dict(mesh=0, translation=[2, 0, 0])],
            meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],
        )

        def glb():
            info = json.dumps(data).encode()
            info += b" " * (-len(info) % 4)
            return (
                struct.pack(
                    "<4sIIII",
                    b"glTF",
                    2,
                    28 + len(info) + len(body),
                    len(info),
                    0x4E4F534A,
                )
                + info
                + struct.pack("<II", len(body), 0x004E4942)
                + body
            )

        measure = py + [ROOT / "roblox-3d-model/scripts/measure.py"]
        m = json.loads(run(measure, glb()))
        assert (
            m["triangles"] == 2
            and m["dimensions"] == [3, 1, 0]
            and m["boundaryEdges"] == 6
        )
        run(measure + ["1"], glb(), 1)
        data["nodes"][0]["children"] = [0]
        run(measure, glb(), 2)
    if "--compiler" in sys.argv:
        compiler = Path(sys.argv[sys.argv.index("--compiler") + 1])
        assert compiler.is_absolute() and compiler.name == "luau-compile"
        with tempfile.TemporaryDirectory() as work:
            for name in ("code", "sfx", "vfx"):
                if name == "vfx":
                    output = run(
                        ["node", v / "scripts/check.cjs", "--luau"],
                        (v / "example.json").read_bytes(),
                    )
                else:
                    output = evaluate(name, load(name), mode="--luau")
                (Path(work) / (name + ".luau")).write_bytes(output)
            files = list(Path(work).glob("*.luau")) + list(
                ROOT.glob("*/references/*.luau")
            )
            run([compiler, "--null", *files])
            print("Compiled", len(files), "Luau sources")
    print("V2 regressions OK")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    audit()
    exercise()
    regressions()
