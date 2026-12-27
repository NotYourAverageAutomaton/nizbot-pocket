#!/usr/bin/env python3
"""NizBot Pocket: put the whole player together. SPDX-License-Identifier: GPL-3.0-or-later
   python3 make_app.py [folder]     (default: app)
Fetches EmulatorJS 4.2.3 and its mGBA core from npm, checks both against the sums below, and writes a folder that any
https server can hand out as it is. A phone can then put it on its home screen, and it also starts without a network.
Left out on purpose: the unrar part (not free software), the zip reader, threads, translations nobody asked for."""
import hashlib, io, json, pathlib, shutil, sys, tarfile, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
NPM = "https://registry.npmjs.org/@emulatorjs/"
GET = {"emulatorjs": "8033a18a3398cae5efd7a4c12a633b10672435977290959633d671365b589639",
       "core-mgba": "9ea664b4f998f6304a49c31a427206e2c12a3c1aa3652765ec5aa6db42cad529"}
OWN = ["index.html", "nizbot-touch.js", "nizbot-touch.css", "app.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "LICENSE", "README.md", "THIRD-PARTY.md", "LICENSE-MPL-2.0", "LICENSE-MIT"]
SRC = ["emulator.css", "loader.js", "version.json"] + ["src/" + n for n in ("emulator.js", "GameManager.js", "compression.js",
       "gamepad.js", "nipplejs.js", "shaders.js", "socket.io.min.js", "storage.js")] + ["compression/extract7z.js"]

def fetch(name):
    with urllib.request.urlopen(f"{NPM}{name}/-/{name}-4.2.3.tgz", timeout=120) as r: data = r.read()
    if hashlib.sha256(data).hexdigest() != GET[name]: sys.exit(f"STOP: {name} is not the file this script was written for. Nothing was written.")
    return tarfile.open(fileobj=io.BytesIO(data))

def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "app")
    if out.exists(): sys.exit(f"STOP: {out} is there already. Choose another folder or remove it yourself.")
    ejs, core = fetch("emulatorjs"), fetch("core-mgba")
    want = [(ejs, "package/LICENSE", "emulatorjs/LICENSE")] + [(ejs, "package/data/" + f, "emulatorjs/data/" + f) for f in SRC]
    want += [(core, f"package/mgba-{k}.data", f"emulatorjs/data/cores/mgba-{k}.data") for k in ("wasm", "legacy-wasm")]
    want += [(core, "package/reports/mgba.json", "emulatorjs/data/cores/reports/mgba.json")]
    files = {to: tar.extractfile(name).read() for tar, name, to in want}
    files.update({n: (HERE / n).read_bytes() for n in OWN})
    stamp = hashlib.sha256(b"".join(k.encode() + hashlib.sha256(files[k]).digest() for k in sorted(files))).hexdigest()[:12]
    sw = (HERE / "sw.js").read_text().replace('"@STAMP@"', json.dumps(stamp)).replace('["@FILES@"]', json.dumps(["./"] + sorted(set(files) - {"index.html"})))
    files["sw.js"] = sw.encode()
    for name, data in files.items():
        p = out / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    print(f"{out}: {len(files)} files, {sum(map(len, files.values())) // 1024} KB, version {stamp}")

if __name__ == "__main__": main()
