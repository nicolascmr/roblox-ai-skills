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


def audit_scenarios():
    def example(skill, name):
        return json.loads((ROOT / ("roblox-" + skill) / (name + ".json")).read_text())

    def test(skill, data, status=0, script="check", svg=False):
        path = ROOT / ("roblox-" + skill) / "scripts" / (script + ".py")
        args = [sys.executable, "-IB", path]
        if svg:
            args.append("--svg")
        out = run(args, json.dumps(data).encode(), status)
        if status != 2:
            return ET.fromstring(out) if svg else json.loads(out)

    u = example("ui", "targets")
    out = test("ui", u)
    assert out["checked"] == 2 and out["touchPairs"] == {"hit": "button"}
    assert out["worldExcluded"] == {"prompt": "BillboardGui"}
    assert "prompt" not in "".join(test("ui", u, svg=True).itertext())
    button, area, world = u["items"]
    world.update(space="SurfaceGui", TextFits=False)
    area.update(parent=2)
    button.update(node=2)
    test("ui", u)
    button.update(TextFits=False)
    assert test("ui", u, 1)["issues"] == [["button", "text overflow"]]
    del button["TextFits"]
    area["active"] = False
    assert "small target" in str(test("ui", u, 1))
    area.update(active=True, clip=[380, 14, 66, 54])
    assert not test("ui", u, 1)["touchPairs"]
    del area["clip"]
    u["items"].append(dict(name="next", touch=True, rect=[448, 14, 48, 54]))
    assert "gap" in str(test("ui", u, 1))
    u["items"][-1].update(rect=[458.99999, 14, 41, 54], touch=False)
    test("ui", u)
    u["items"][-1] = dict(button, name="other")
    assert not test("ui", u, 1)["touchPairs"]
    u["items"].pop()
    area.update(extends="button", touchArea=False, parent=4)
    test("ui", u)
    area.update(space="typo")
    test("ui", u, 2)
    u = example("ui", "targets")
    for item in u["items"][:2]:
        item.update(rect=[375, 14, 80, 54], background=True, group="buy")
    u["groups"] = [dict(name="buy", within=[375, 14, 80, 54], maxGap=5)]
    test("ui", u)
    u["modal"] = True
    assert "verify background input" in str(test("ui", u, 1))

    d = example("code", "decisions")
    test("code", d, 0, "decisions")
    bad = d["cases"][1]
    bad.update(client=True, server=True, changed=True)
    flags = test("code", d, 1, "decisions")["cases"]["invalid"]
    assert len(flags) == 3 and "unexpected mutation" in flags
    bad.update(server=False)
    assert "client/server disagreement" in str(test("code", d, 1, "decisions"))
    bad.update(server=None)
    assert "server unobserved" in str(test("code", d, 1, "decisions"))
    bad.update(server=1)
    test("code", d, 2, "decisions")

    m = example("map", "vehicles")
    assert test("map", m)["vehicles"]["heavy"]["offsetY"] == 1
    del m["padding"]
    for v in m["vehicles"]:
        v["padding"] = 0
    test("map", m)
    m["obstacles"][0]["center"][2] = 5
    out = test("map", m, 1)
    assert out["issues"] == ["heavy"] and "crossing" in str(out["vehicles"]["heavy"])
    test("map", m, 1, svg=True)
    m["vehicles"].append(m["vehicles"][0])
    test("map", m, 2)

    a = example("3d-model", "inventory")
    out = test("3d-model", a, 0, "inventory")
    assert (
        out["sourceOnly"] == ["draft"] and out["verifiedImportSourceTriangles"] == 1350
    )
    assert out["runtime"]["robots"]["sourceTriangleEstimate"] is None
    assert out["totals"]["meshParts"] == 6
    a["limits"]["otherParts"] = 55
    a["runtime"][1]["expected"] = "mesh"
    assert len(test("3d-model", a, 1, "inventory")["issues"]) == 2
    a["runtime"][1]["verifiedImport"] = True
    test("3d-model", a, 2, "inventory")
    a = example("3d-model", "inventory")
    a["sources"] = []
    a["runtime"].pop(0)
    del a["runtime"][0]["source"]
    assert test("3d-model", a, 0, "inventory")["totals"]["otherParts"] == 60

    h = example("game-health", "playtest")
    assert test("game-health", h, 0, "playtest")["eligible"] == 1
    done, paused = h["trials"]
    h["trials"].extend([dict(done, assisted=True), dict(paused, outcome="stopped")])
    done["seconds"][-1] = 60
    out = test("game-health", h, 1, "playtest")
    assert out["eligible"] == 2 and out["completed"] == 1 and out["underTarget"] == 0
    assert out["funnel"][2]["stoppedBefore"] == 1 and "rate" not in out
    h["trials"] = [paused]
    assert test("game-health", h, 1, "playtest")["eligible"] == 0
    paused.update(seconds=[9, 1])
    test("game-health", h, 2, "playtest")
    paused.update(seconds=[], userId=1)
    test("game-health", h, 2, "playtest")

    s = example("sfx", "actions")
    assert test("sfx", s)["needsListening"] == ["pickup"]
    first, second = s["actions"]
    first.update(role="missing")
    second.update(observation="silent")
    out = test("sfx", s, 1)["coverage"]
    assert out["pickup"]["gap"] == "missing role" and out["bonus"]["gap"] == "silent"
    s["roles"]["collect"][0]["loaded"] = False
    assert test("sfx", s, 1)["coverage"]["bonus"]["gap"] == "no usable variant"
    second.update(observation="typo")
    test("sfx", s, 2)
    second.update(observation="wired")
    s["roles"] = {}
    assert len(test("sfx", s, 1)["issues"]) == 2
    s["roles"] = {"collect": []}
    assert test("sfx", s, 1)["coverage"]["bonus"]["gap"] == "no usable variant"
    print("V2.1 audit scenarios OK")

    ui = example("ui", "billboards")
    assert not test("ui", ui)["needsCapture"]
    hint = ui["billboards"][0]
    del hint["seen"]
    assert test("ui", ui)["needsCapture"] == ["hint"]
    hint.update(status="rayHit", alwaysOnTop=False)
    assert "inspect billboard" in str(test("ui", ui, 1))
    hint.update(status="candidate", seen=False)
    assert "capture differs from projection" in str(test("ui", ui, 1))
    ui.update(example("ui", "targets"))
    assert test("ui", ui, 1)["checked"] == 2
    hint.update(seen=1)
    test("ui", ui, 2)
    hint.update(seen=False, expected=False, status="outside", rect=[-200000, 6, 40, 40])
    test("ui", ui)
    hint.update(status="rayHit", alwaysOnTop=True)
    test("ui", ui, 2)

    m = example("map", "casts")
    assert test("map", m)["matches"] == 2
    for angle, dims in [(90, [2, 2, 20]), (-90, [2, 2, 20]), (0, [20, 2, 2])]:
        start, end = [-15, 0, 0], [15, 0, 0]
        tangent = dict(
            size=dims,
            padding=0,
            path=[start + [angle], end + [angle]],
            obstacles=[dict(center=[0, 0, 2], size=[2, 2, 2], yaw=0)],
            blockcasts=[
                dict(
                    vehicle="body",
                    segment=1,
                    origin=start,
                    finish=end,
                    yaw=angle,
                    size=dims,
                    hit=False,
                )
            ],
        )
        assert test("map", tangent)["matches"] == 1
    heavy = m["blockcasts"][1]
    m["obstacles"][0]["center"][2] = 5
    assert test("map", m, 1)["comparisons"][1]["status"] == "hit mismatch"
    heavy.update(hit=True, distance=11)
    assert test("map", m, 1)["matches"] == 2
    del heavy["distance"]
    out = test("map", m, 1)
    assert out["matches"] == 1 and out["hitOnly"] == 1
    heavy["distance"] = 11.3
    assert test("map", m, 1)["comparisons"][1]["status"] == "distance mismatch"
    heavy["size"][1] = 2
    assert test("map", m, 1)["comparisons"][1]["status"] == "geometry mismatch"
    heavy["size"][1] = 5
    m["obstacles"][0]["center"] = [-15, 2, 0]
    assert test("map", m, 1)["comparisons"][0]["status"] == "initial overlap"
    m["blockcasts"].append(heavy)
    test("map", m, 2)
    m = example("map", "casts")
    m["blockcasts"] = []
    assert test("map", m, 1)["matches"] == 0
    m.update(
        vehicles=[m["vehicles"][0]],
        blockcasts=[dict(vehicle="light", segment=1, skip="turn")],
    )
    m["path"][1][-1] = 45
    assert test("map", m, 1)["comparisons"][0]["status"] == "turn"

    p = example("3d-model", "pool")
    activity = p["runtime"][0]["activity"]
    assert test("3d-model", p, 0, "inventory")["sampled"]["movedParts"] == 18
    activity.update(parked=3)
    test("3d-model", p, 2, "inventory")
    activity.update(parked=2, visibleEstimate=4)
    test("3d-model", p, 2, "inventory")
    activity.update(visibleEstimate=2, movedParts=1)
    test("3d-model", p, 2, "inventory")
    activity.update(movedParts=0, moved=0, compared=0, comparedParts=0)
    assert test("3d-model", p, 0, "inventory")["sampled"]["compared"] == 0

    h = example("game-health", "timed")
    t = h["trials"][0]
    assert test("game-health", h, 0, "playtest")["medianCompletionSeconds"] == 28
    t["timing"]["splits"][-1].update(play=23, intervention=1)
    test("game-health", h, 2, "playtest")
    t["timing"]["total"].update(play=23, intervention=1)
    assert test("game-health", h, 1, "playtest")["eligible"] == 0
    h["trials"].insert(0, dict(seconds=[4], assisted=False, outcome="stopped"))
    out = test("game-health", h, 1, "playtest")
    assert (
        out["timing"][0]["trial"] == 2
        and out["excludedInterventions"] == 1
        and out["eligible"] == 1
    )
    t["assisted"] = True
    out = test("game-health", h, 1, "playtest")
    assert out["excludedInterventions"] == 0 and out["excludedAssisted"] == 1
    u = example("ui", "switch")
    out = test("ui", u)
    assert out["bothDirections"] and out["billboards"]["action"]["captureMismatch"]
    u["inputSequence"][1]["shown"] = "key"
    assert test("ui", u, 1)["issues"][0][2] == "stale input hint"
    u["inputSequence"].pop()
    assert not test("ui", u, 1)["bothDirections"]
    del u["billboards"][0]["captures"]["studio_window"]
    assert test("ui", u, 1)["needsCapture"] == ["action"]
    h = example("game-health", "events")
    out = test("game-health", h, 0, "playtest")
    assert [r["seconds"] for r in out["eventIntervals"]] == [2, .25, 4]
    h["eventPairs"][1]["end"] = "ready"
    test("game-health", h, 2, "playtest")
    a = example("code", "assembly")
    assert test("code", a, 0, "assembly")["areaRatio"] == 1
    a["parts"][1]["min"] = [2, 1, 0]
    assert test("code", a, 1, "assembly")["detached"] == ["arm"]
    a.update(contact="edge", maxAreaRatio=2)
    test("code", a, 0, "assembly")
    a["parts"][1]["min"] = [0, 0, 0]
    test("code", a, 1, "assembly")
    a["parts"][1]["size"] = [0, 0, 0]
    test("code", a, 2, "assembly")
    print("V2.2 + V2.3 audit scenarios OK")


def luau_probes(cli):
    assert cli.is_absolute() and cli.name == "luau"
    base = ROOT.parent / "tests"
    run([cli, base / "measurements.luau"])
    with tempfile.TemporaryDirectory() as work:
        stub = (base / "engine.luau").read_text()
        harness = [stub]
        for key, skill in (
            ("timer", "game-health"),
            ("pool", "3d-model"),
            ("blockcasts", "map"),
            ("billboards", "ui"),
        ):
            src = (
                ROOT / ("roblox-" + skill) / "references" / (key + ".luau")
            ).read_text()
            harness.append(f"local {key} = (function()\n{src}\nend)()")
        harness.append((base / "probes.luau").read_text())
        suite = Path(work) / "probes.luau"
        suite.write_text("\n".join(harness))
        assert b"V2.2 collectors OK" in run([cli, suite])
    print("Luau collectors OK")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    audit()
    exercise()
    regressions()
    audit_scenarios()
    if "--luau" in sys.argv:
        luau_probes(Path(sys.argv[sys.argv.index("--luau") + 1]))
