#!/bin/bash
# SMS Plus GX for EmulatorJS 4.2.3 with a sound chip file under a free license. SPDX-License-Identifier: GPL-3.0-or-later
# The core and the player around it (RetroArch) are EmulatorJS's own copies, as they stood when EmulatorJS built its 4.2.3 cores.
set -e
CORE=c642bbd0680b5959180a420036108893d0aec961 PLAYER=6dd4353937ef48b6ec0bfbdbb15d1c5992d86927 J=${JOBS:-2}
get() { git init -q "$3"; git -C "$3" fetch -q --depth 1 "https://github.com/EmulatorJS/$1.git" "$2"; git -C "$3" checkout -q FETCH_HEAD; [ "$(git -C "$3" rev-parse HEAD)" = "$2" ]; }
get RetroArch $PLAYER RetroArch; get smsplus-gx $CORE smsplus; export SOURCE_DATE_EPOCH=1749928850
cd smsplus; patch -p1 < /recipe/sms-free-sound.patch; mkdir -p /work/bc/normal /work/bc/legacy /work/EmulatorJS/data/cores
for k in normal legacy; do
  rm -f ./*.bc; emmake make -f Makefile.libretro clean > /dev/null
  emmake make -j"$J" -f Makefile.libretro platform=emscripten INITIAL_HEAP=268435456 AUTO_MEMORY_GROWTH=1 $([ $k = legacy ] && echo EMULATORJS_LEGACY=1)
  mv ./*.bc /work/bc/$k/smsplus_libretro_emscripten.bc
done
cp docs/license /work/license.txt
cd ../RetroArch/emulatorjs; sed -i "s/-j\$(nproc)/-j$J/g" build-emulatorjs.sh
for k in normal legacy; do rm -f ./*.bc; cp /work/bc/$k/*.bc .; emmake ./build-emulatorjs.sh --clean $([ $k = legacy ] && echo --legacy); done
printf '%s' '{"name":"smsplus","extensions":["sms","gg","sg"],"options":{},"save":"srm","license":"license.txt","repo":"https://github.com/EmulatorJS/smsplus-gx"}' > /work/core.json
printf '%s' '{"minimumEJSVersion":"4.2.3"}' > /work/build.json
# packed again with fixed times and a fixed order, so that the same sources give the same file
for f in smsplus-wasm.data smsplus-legacy-wasm.data; do
  d=$(mktemp -d); (cd "$d"; 7z x "/work/EmulatorJS/data/cores/$f" > /dev/null; cp /work/core.json /work/license.txt /work/build.json .; touch -d @$SOURCE_DATE_EPOCH ./*
  7z a -t7z -mx=9 -mmt=1 -mtc=off -mta=off /tmp/p.7z build.json core.json license.txt smsplus_libretro.js smsplus_libretro.wasm > /dev/null; sha256sum ./* ); mv /tmp/p.7z "/out/$f"
done
cd /out; sha256sum ./*.data
