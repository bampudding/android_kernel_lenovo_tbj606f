#!/usr/bin/env bash
# Reproduce the #1522 build from this source branch using the public certificate.
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${CLANG_BIN:?set to clang-r353983c bin directory}"
: "${CROSS_BIN:?set to aarch64-linux-android-4.9 bin directory}"
OUT=${OUT:-"$PWD/out"}
mkdir -p "$OUT"
cp p11-final/kernel/config-1522 "$OUT/.config"
export PATH="$CLANG_BIN:$CROSS_BIN:$PATH"
export KBUILD_BUILD_TIMESTAMP="Mon Dec 14 00:00:00 UTC 2026" KBUILD_BUILD_USER=root KBUILD_BUILD_HOST=fedora-heart KBUILD_BUILD_VERSION=1522
make LOCALVERSION=+ O="$OUT" ARCH=arm64 CC="$CLANG_BIN/clang" CROSS_COMPILE=aarch64-linux-android- CLANG_TRIPLE=aarch64-linux-gnu- CONFIG_MODULE_SIG_KEY="$PWD/p11-final/kernel/module-public-certificate.pem" -j"${JOBS:-24}" Image
