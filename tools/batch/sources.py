"""Reuse only reviewed, byte-pinned pieces of the old tests. No Android packing."""
import hashlib
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
STAGE = "8gb-stage1-bootimg"
PINS = {
    "8gb-stage1-bootimg": "8abe352e52561cf899aaf703d13d3b39b44798e23ac2a165eefe573fcada4e4e",
    "v14": "9063a59144acc6578ece72dca9388e86c645821e069ff2b5eca2747637232ce3",
    "v15": "ad3f2bd3d9ffad3b7303b73b7800c4c948f66a5a9d7d351c992e492f0dfb283b",
    "v16": "11ec1a094683b8e75eaf6a90780d7c24f2956e385d54c2f58a637fb8ef2cfd96",
    "v18": "9890d4d12707bc7fae8c2c4b0a548c7de5f3f65bf2008144f625576926d2b949",
    "v21": "4b04ac49a82517d548f992934ed8df3984c113b711f7b4ec5c4d1610b21d2e7d",
}


def section(text, start, end):
    if text.count(start) != 1:
        raise ValueError(f"ambiguous boundary: {start}")
    pos = text.index(start)
    return text[pos:text.index(end, pos)]


def script(name):
    raw = (WORKFLOWS / f"caihong-{name}.yml").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"{name}: source changed, review before updating pin")
    job, = yaml.safe_load(raw)["jobs"].values()
    body = job["steps"][0]["run"]
    subprocess.run(["bash", "-n"], input=body, text=True, check=True)
    # bash -n does not parse the Python inside heredocs.
    for code in re.findall(r"^cat > [^ ]+\.py <<'END_FILE'\n(.*?)^END_FILE$", body, re.M | re.S):
        compile(code, name, "exec")
    return body


def simulation(name):
    body = script(name)
    begin = body.index("cat > ")
    end = body.index("env/bin/python emu.py | tee summary.json")
    return "set -euo pipefail\n" + body[begin:end] + "env/bin/python emu.py > summary.json\n"


def stage_scripts():
    body = script(STAGE)
    fetch = section(body, 'fetch_source() {', "stage=extract-dtb")
    overlay = section(body, "stage=source-overlay", "stage=bounded-loader")
    bounded = section(body, "stage=bounded-loader", "stage=BaseTools")
    for part in (overlay, bounded):
        code, = re.findall(r"<<'PY'[^\n]*\n(.*?)^PY$", part, re.M | re.S)
        compile(code, STAGE, "exec")
    tools = section(body, 'mkdir "$CONF_PATH"', 'stage=EDK-II-interactive')
    env = section(body, 'export WORKSPACE=', 'mkdir "$CONF_PATH"')
    shim = section(body, 'stage=BootShim', 'stage=ramdisk-menu')
    inspect = section(body, 'import gzip, hashlib, json, lzma,', "dtb = (out_dir /")
    marker = "    return {'fd_sha256': sha(image)"
    assert inspect.count(marker) == 1
    inspect = inspect.replace(marker, "    extra = inspect_stage(inner,sec,src_mem,expect_probe_reset,sections,only,pe64,sha,out_dir)\n" +
                              marker.replace("return {", "return {**extra, "))
    inspect += "\n" + Path(__file__).with_name("fv_checks.py").read_text()
    inspect += """
report = audit_fd(Path(sys.argv[4]), has_probe)
print(json.dumps(report))
"""
    compile(inspect, "fv_audit.py", "exec")
    scripts = dict(fetch=fetch, overlay=overlay, bounded=bounded, tools=tools, shim=shim)
    for key, code in scripts.items():
        prefix = 'set -euo pipefail\ncd "$root"\n'
        if key in ("tools", "shim"):
            prefix += env
        if key == "shim":
            prefix += 'cd "$WORKSPACE"\n'
        scripts[key] = prefix + code
        subprocess.run(["bash", "-n"], input=scripts[key], text=True, check=True)
    return scripts, env, inspect
