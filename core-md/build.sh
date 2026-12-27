#!/bin/bash
# ClownMDEmu for EmulatorJS 4.2.3. SPDX-License-Identifier: GPL-3.0-or-later
# The player around it (RetroArch) is EmulatorJS's own copy, as it stood when EmulatorJS built its 4.2.3 cores.
set -e
CORE=a4e557c73258e890fd94542d88c6249d8d98ed75 PLAYER=6dd4353937ef48b6ec0bfbdbb15d1c5992d86927 J=${JOBS:-2} NM=/emsdk/upstream/bin/llvm-nm
get() { git init -q "$3"; git -C "$3" fetch -q --depth 1 "https://github.com/$1.git" "$2"; git -C "$3" checkout -q FETCH_HEAD; [ "$(git -C "$3" rev-parse HEAD)" = "$2" ]; }
get EmulatorJS/RetroArch $PLAYER RetroArch; get Clownacy/clownmdemu-libretro $CORE core; export SOURCE_DATE_EPOCH=1749928850
git -C core submodule update -q --init --recursive; git -C core submodule status --recursive | awk '{print $1, $2}' > /out/submodules.txt
cd core; (cd common/core/libraries/clown68000; git apply /recipe/md-loop.patch); mkdir -p /work/EmulatorJS/data/cores
# every license text of every part that is compiled in, each under its own path
find . -type f \( -iname 'licen[cs]e*' -o -iname 'copying*' \) | LC_ALL=C sort | while read -r f; do printf '\n==== %s ====\n\n' "${f#./}"; cat "$f"; done > /work/license.txt; cat /recipe/more-licenses.txt >> /work/license.txt
# The player brings some of the same libraries (CD images, unpacking). Every name the core defines, but the ones the player calls (retro_...),
# gets a prefix while compiling, so both can live in one program.
emmake make -j"$J" platform=emscripten > /dev/null
$NM --defined-only --extern-only ./*.bc | awk 'NF==3 {print $3}' | grep -vE '^retro_|^__|^main$' | LC_ALL=C sort -u | awk '{print "#define " $1 " clownmd_" $1}' > /work/rename.h
emmake make platform=emscripten clean > /dev/null; rm -f ./*.bc
EMCC_CFLAGS="-include /work/rename.h -O3" emmake make -j"$J" platform=emscripten > /dev/null; mv ./*.bc /work/core.bc
# The player makes every function able to stop and go on later (ASYNCIFY). The core's inside never does; left out, it runs three times as fast.
$NM --defined-only /work/core.bc | awk 'NF==3 && ($2=="T"||$2=="t") {print $3}' | grep -vE '^retro_|^\.L' | LC_ALL=C sort -u > /work/noasync.txt
cd ../RetroArch/emulatorjs; sed -i "s/-j\$(nproc)/-j$J/g" build-emulatorjs.sh; sed -i 's#-s ASYNCIFY=1 -s ASYNCIFY_STACK_SIZE=8192$#& -s ASYNCIFY_REMOVE=@/work/noasync.txt#' ../Makefile.emulatorjs; [ "$(grep -c '@/work/noasync.txt' ../Makefile.emulatorjs)" = 1 ]
for k in normal legacy; do rm -f ./*.bc; cp /work/core.bc clownmdemu_libretro_emscripten.bc; emmake ./build-emulatorjs.sh --clean $([ $k = legacy ] && echo --legacy) > /dev/null; done
printf '%s' '{"name":"clownmdemu","extensions":["md","gen"],"options":{},"save":"srm","license":"license.txt","repo":"https://github.com/Clownacy/clownmdemu-libretro"}' > /work/core.json
printf '%s' '{"minimumEJSVersion":"4.2.3"}' > /work/build.json
# packed again with fixed times and a fixed order, so that the same sources give the same file
for f in clownmdemu-wasm.data clownmdemu-legacy-wasm.data; do
  d=$(mktemp -d); (cd "$d"; 7z x "/work/EmulatorJS/data/cores/$f" > /dev/null; cp /work/core.json /work/license.txt /work/build.json .; touch -d @$SOURCE_DATE_EPOCH ./*
  7z a -t7z -mx=9 -mmt=1 -mtc=off -mta=off /tmp/p.7z build.json core.json license.txt clownmdemu_libretro.js clownmdemu_libretro.wasm > /dev/null; sha256sum ./* ); mv /tmp/p.7z "/out/$f"
done
cp /work/license.txt /out/; cd /out; sha256sum ./*.data
