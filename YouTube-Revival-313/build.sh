#!/bin/sh
set -eu
: "${THEOS:?Theos isolé requis}"
test -d "$THEOS/sdks/iPhoneOS3.1.3.sdk"
for cmd in otool lipo dpkg-deb ldid; do command -v "$cmd"; done
make clean
make package FINALPACKAGE=1 PACKAGE_VERSION=0.1.0 THEOS_PACKAGE_COMPRESSION_TYPE=gzip
deb=packages/ch.revival.youtube313_0.1.0_iphoneos-arm.deb
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
dpkg-deb -x "$deb" "$tmp"
dir="$tmp/Library/MobileSubstrate/DynamicLibraries"
cmp Revival.plist "$dir/Revival.plist"
file="$dir/Revival.dylib"
lipo -verify_arch armv7 "$file"
otool -L "$file"
otool -l "$file" | grep -A3 LC_VERSION_MIN_IPHONEOS | grep 'version 3.1.3'
ar t "$deb" | grep -x control.tar.gz
ar t "$deb" | grep -x data.tar.gz
cp "$deb" packages/youtube-revival313_0.1.0_iphoneos-arm.deb
