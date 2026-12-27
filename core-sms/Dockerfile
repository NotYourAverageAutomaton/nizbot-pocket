# Builds the .sms core of NizBot Pocket (SMS Plus GX) from fixed public sources. SPDX-License-Identifier: GPL-3.0-or-later
#   docker build -t nizbot-sms-core core-sms
#   mkdir out && chmod 777 out && docker run --rm --cap-drop ALL --security-opt no-new-privileges -v "$PWD/out:/out" nizbot-sms-core
FROM emscripten/emsdk@sha256:af45409f3199d88db4b1b03af0098532c8fb33a375ac257463eeb0a622870d06
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends p7zip-full git make >/dev/null
RUN useradd -m -u 2000 builder && mkdir /work && chown builder /work && chmod -R a+rwX /emsdk/upstream/emscripten/cache
COPY build.sh sms-free-sound.patch /recipe/
USER builder
WORKDIR /work
CMD ["bash", "/recipe/build.sh"]
