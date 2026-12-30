#!/bin/bash
# From the Windows project root in Kali WSL: bash tools/manet-xnu27.sh [llvm|cctools]
# The cctools build reuses the first LLVM build's upstream source and SDK headers.
# Build only. Never send the output to a device.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
work=$HOME/manet-build
mkdir -p "$work" "$work/hk"
cd "$work"
export JOBS=${JOBS:-6} TOOLCHAIN=${1:-llvm} XNU_CLANG_DIR=/usr/lib/llvm-21/bin
export PATH=$XNU_CLANG_DIR:$PATH
export XNU_SRC=$work/xnu-12377-hakios XNUDEPS=$work/xnu-12377-hakios-deps
log=$work/kernel27.log
case $TOOLCHAIN in
    llvm) ;;
    cctools)
        export THEOS=$work/theos
        if [[ ! -f ios-toolchain.tar.xz ]]; then
            curl -fLsS --retry 3 -C - -o ios-toolchain.tar.xz.part \
                https://github.com/L1ghtmann/llvm-project/releases/download/test-210562a/iOSToolchain-x86_64.tar.xz
            echo 'a72a7a577e2fbe2838b6b5e9c72034fa7d114af96f0e1d4b016f18730ce4056e  ios-toolchain.tar.xz.part' | sha256sum -c -
            mv -n ios-toolchain.tar.xz.part ios-toolchain.tar.xz
        fi
        echo 'a72a7a577e2fbe2838b6b5e9c72034fa7d114af96f0e1d4b016f18730ce4056e  ios-toolchain.tar.xz' | sha256sum -c -
        if [[ ! -e "$THEOS/toolchain" ]]; then
            mkdir -p "$THEOS/toolchain"
            tar -xJf ios-toolchain.tar.xz -C "$THEOS/toolchain"
        fi
        "$THEOS/toolchain/linux/iphone/bin/ld" -v
        base=$XNU_SRC
        XNU_SRC=$work/xnu27-cc
        XNUDEPS=$work/xnu27-cc-deps
        log=$work/kernel27-cc.log
        mkdir -p "$XNUDEPS"
        for d in stage1 MacOSX26.5.sdk; do
            test -d "$base-deps/$d"
            if [[ ! -e "$XNUDEPS/$d" ]]; then ln -s "$base-deps/$d" "$XNUDEPS/$d"; fi
        done
        if [[ ! -e "$XNU_SRC" ]]; then
            source hk/kernel/UPSTREAM
            mirror=$work/xnu-cc-upstream.git
            if [[ ! -d "$mirror" ]]; then git clone --bare --no-hardlinks "$base" "$mirror"; fi
            test "$(git -C "$mirror" rev-parse upstream)" = "$UPSTREAM_COMMIT"
            git -C "$mirror" rev-parse -q --verify "refs/tags/$UPSTREAM_TAG" || git -C "$mirror" tag "$UPSTREAM_TAG" upstream
            bash hk/kernel/assemble.sh --from "$mirror" "$XNU_SRC"
        fi
        ;;
    *) exit 2 ;;
esac
export DARWIN_SDK=$work/iPhoneOS27.2.sdk XNU_SDK_VERSION=27.2
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.version GIT_CONFIG_VALUE_0=HTTP/1.1
for t in clang ld64.lld llvm-libtool-darwin llvm-nm llvm-otool; do
    test -x "$XNU_CLANG_DIR/$t" || { echo "missing $t" >&2; exit 1; }
done
if [[ ! -e "$DARWIN_SDK" ]]; then
    unzip -q /mnt/e/ios-archive/work/sdk/iPhoneOS27.2.sdk.zip 'iPhoneOS27.2.sdk/*'
fi
test -L "$DARWIN_SDK/usr/include/pthread.h"
test -f "$DARWIN_SDK/usr/include/pthread.h"
if [[ ! -e hk/kernel/build.sh ]]; then
    cp -a "$root/hk/." hk/
fi
# Do not overwrite local changes in the Linux copy.
for f in fs/ramfs/ramfs.c kernel/patches/0005-vm.patch kernel/patches/0006-bsd-process.patch arch/arm64/boot/dts/manet/board.dts arch/arm64/kernel/loader_return.c \
    drivers/iokit/MiniIOSurface.cpp \
    arch/arm64/boot/dts/manet/soc.dtsi drivers/board/drivers.c drivers/board/goodix.c drivers/board/rpmh_active_v3.h \
    kernel/patches/0002-platform-arm64.patch fs/apfs/apfs_vnops.c fs/apfs/apfs_lib.c drivers/iokit/MiniIOMobileFramebuffer.cpp; do
    cmp "$root/hk/$f" "hk/$f"
done
cd hk
if [[ ! -x "$XNUDEPS/stage1/host/bin/tcsh" ]]; then
    LIBS=-l:libcrypt.so.1 bash kernel/deps/stage1.sh "$XNUDEPS/stage1"
fi
bash kernel/build.sh -j"$JOBS" 2>&1 | tee "$log"
image=$XNU_SRC/BUILD/obj/mach.development.bcm2837
test -s "$image"
grep -q manet "$XNUDEPS/boards/board_table.h"
"$XNU_CLANG_DIR/llvm-otool" -hv "$image"
sha256sum "$image"
