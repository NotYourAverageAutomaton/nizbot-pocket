#!/usr/bin/env python3
"""NizBot Pocket: put the whole player together. SPDX-License-Identifier: GPL-3.0-or-later
   python3 make_app.py [folder]     (default: app)
Fetches EmulatorJS 4.2.3 and its cores mGBA and Nestopia from npm, checks all three against the sums below, adds our own
builds of SMS Plus GX and ClownMDEmu (folders core-sms and core-md, each with its recipe), and writes a folder that any https server can hand out as it is. A phone can then put it on its home screen, and it also starts without a network.
Left out on purpose: the unrar part (not free software), its zip reader (nizbot-open.js does that), its other cores, threads, translations nobody asked for."""
import re, hashlib, io, json, pathlib, shutil, sys, tarfile, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
NPM = "https://registry.npmjs.org/@emulatorjs/"
GET = {"emulatorjs": "8033a18a3398cae5efd7a4c12a633b10672435977290959633d671365b589639",
       "core-mgba": "9ea664b4f998f6304a49c31a427206e2c12a3c1aa3652765ec5aa6db42cad529",
       "core-nestopia": "823518f6be429bfc4d879abeea311f2900a4aa8198cb9ddfd7b95005cf102dd8"}
OWN = ["index.html", "nizbot-touch.js", "nizbot-open.js", "nizbot-store.js", "nizbot-words.js", "nizbot-one.js", "nizbot-keep.js", "nizbot-looks.js", "nizbot-house.js", "nizbot-replay.js", "nizbot-door.js", "nizbot-door.css", "nizbot-case.css", "nizbot-look-robot.css", "nizbot-look-glass.css", "nizbot-look-brass.css", "nizbot-look-walnut.css", "first.png", "look-robot.webp", "look-glass.webp", "look-brass.webp", "look-walnut.webp", "nizbot-touch.css", "app.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "LICENSE", "README.md", "THIRD-PARTY.md", "LICENSE-MPL-2.0", "LICENSE-LGPL-2.1", "LICENSE-MIT", "LICENSE-BSD-3-Clause"]
SMS = {"smsplus-wasm.data": "7879304e59053daab6d2eb466516068d021859c2733c8945879c074436fe5ca4", "smsplus-legacy-wasm.data": "1030897990a46ec4b8d3557b1274f77d86cc18c32f41b09873594b4d80e8f1b9"}      # built by core-sms/build.sh
MD = {"clownmdemu-wasm.data": "905ccb61e8760edd1a39f046d43be04eebd41a59fc9b753165d6e602728e8e42", "clownmdemu-legacy-wasm.data": "bd6e663b393aecbe9062e826990d53c851a260194f1a956a15ee05b9d46ad3a2"}      # built by core-md/build.sh, twice, equal
SRC = ["emulator.css", "loader.js", "version.json"] + ["src/" + n for n in ("emulator.js", "GameManager.js", "compression.js",
       "gamepad.js", "nipplejs.js", "shaders.js", "socket.io.min.js", "storage.js")] + ["compression/extract7z.js"]

# five signs in the engine's menu name no origin: these are ours, drawn by Lens
SIGNS = {
    'saveSavFiles': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 9.5H5.5A1.5 1.5 0 0 0 4 11v8.5A1.5 1.5 0 0 0 5.5 21h13a1.5 1.5 0 0 0 1.5-1.5V11a1.5 1.5 0 0 0-1.5-1.5H16M9 18h6"/><path d="M12 13.5V2.5M8.5 6L12 2.5 15.5 6"/></g></svg>',
    'loadSavFiles': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 9.5H5.5A1.5 1.5 0 0 0 4 11v8.5A1.5 1.5 0 0 0 5.5 21h13a1.5 1.5 0 0 0 1.5-1.5V11a1.5 1.5 0 0 0-1.5-1.5H16M9 18h6"/><path d="M12 2.5v11.5M8.5 10.5L12 14l3.5-3.5"/></g></svg>',
    'cacheManager': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="3" width="17" height="18" rx="2.5"/><path d="M3.5 12h17M10 7.5h4M10 16.5h4"/></g></svg>',
    'exitEmulation': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3H4.5A1.5 1.5 0 0 0 3 4.5v15A1.5 1.5 0 0 0 4.5 21H10M10 3l3 2v14l-3 2zM16.5 12h5M18.5 9l3 3-3 3"/></g></svg>',
    'diskButton': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="2.5"/><path d="M12 6a6 6 0 0 1 6 6"/></g></svg>',
}

def signs(js):
    for name, path in SIGNS.items():
        js, n = re.subn(r"(\n        " + name + r": \{\n            visible: true,\n            icon: ')<svg.*?</svg>'", lambda m: m.group(1) + path + "'", js, flags=re.S)
        if n != 1: sys.exit(f"STOP: the sign {name} is not where it was in EmulatorJS 4.2.3. Nothing was written.")
    return "/* Part of EmulatorJS 4.2.3 (GPL-3.0), changed for NizBot Pocket on 2026-12-27: five signs of the menu are drawn anew, nothing else. */\n" + js

def fetch(name):
    with urllib.request.urlopen(f"{NPM}{name}/-/{name}-4.2.3.tgz", timeout=120) as r: data = r.read()
    if hashlib.sha256(data).hexdigest() != GET[name]: sys.exit(f"STOP: {name} is not the file this script was written for. Nothing was written.")
    return tarfile.open(fileobj=io.BytesIO(data))

def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "app")
    if out.exists(): sys.exit(f"STOP: {out} is there already. Choose another folder or remove it yourself.")
    ejs = fetch("emulatorjs")
    want = [(ejs, "package/LICENSE", "emulatorjs/LICENSE")] + [(ejs, "package/data/" + f, "emulatorjs/data/" + f) for f in SRC]
    for name in ("mgba", "nestopia"):
        core = fetch("core-" + name)
        want += [(core, "package/" + f, "emulatorjs/data/cores/" + f) for f in (f"{name}-wasm.data", f"{name}-legacy-wasm.data", f"reports/{name}.json")]
    files = {to: tar.extractfile(name).read() for tar, name, to in want}
    files.update({n: (HERE / n).read_bytes() for n in OWN})
    for folder, core, pins in (("core-sms", "smsplus", SMS), ("core-md", "clownmdemu", MD)):
        for n, pin in pins.items():
            files["emulatorjs/data/cores/" + n] = data = (HERE / folder / n).read_bytes()
            if hashlib.sha256(data).hexdigest() != pin: sys.exit(f"STOP: {folder}/{n} is not the file this script was written for. Nothing was written.")
        files[f"emulatorjs/data/cores/reports/{core}.json"] = json.dumps({"core": core, "buildStart": pins[f"{core}-wasm.data"][:12], "options": {}}).encode()
    files["emulatorjs/data/src/emulator.js"] = signs(files["emulatorjs/data/src/emulator.js"].decode()).encode()
    # EmulatorJS brings 14 picture filters by other people, half of them without a word about their license: none of them is handed on
    files["emulatorjs/data/src/shaders.js"] = b"""/* Part of EmulatorJS 4.2.3 (GPL-3.0), changed for NizBot Pocket on 2026-12-27: the 14 picture filters that stood here are left out.
   Our own three are in nizbot-looks.js. */
window.EJS_SHADERS = {};
"""
    files["LICENSES-CLOWNMDEMU.txt"] = (HERE / "core-md/LICENSES.txt").read_bytes()
    stamp = hashlib.sha256(b"".join(k.encode() + hashlib.sha256(files[k]).digest() for k in sorted(files))).hexdigest()[:12]
    sw = (HERE / "sw.js").read_text().replace('"@STAMP@"', json.dumps(stamp)).replace('{"@FILES@": ""}', json.dumps({"./" if k == "index.html" else k: hashlib.sha256(files[k]).hexdigest() for k in sorted(files)}))
    files["sw.js"] = sw.encode()
    for name, data in files.items():
        p = out / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    print(f"{out}: {len(files)} files, {sum(map(len, files.values())) // 1024} KB, version {stamp}")

if __name__ == "__main__": main()
