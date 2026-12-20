#!/bin/sh
set -eu
cd "$(dirname "$0")"
sdk=${IOS_SDK:-"$HOME/theos/sdks/iPhoneOS9.3.sdk"}
ld="$(xcode-select -p)/usr/bin/ld-classic"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
root="$tmp/stage"
dir="$root/Library/MobileSubstrate/DynamicLibraries"
mkdir -p "$root/DEBIAN" "$dir" packages
cp control "$root/DEBIAN/control"
cp Revival.plist "$dir/"
file="$dir/Revival.dylib"
/usr/bin/clang -target armv7-apple-ios3.1.3 -isysroot "$sdk" -Oz -fno-objc-arc -Werror=unguarded-availability -c Revival.m -o "$tmp/tweak.o"
"$ld" -arch armv7 -dylib -flat_namespace -ios_version_min 3.1.3 -sdk_version 9.3 -syslibroot "$sdk" -install_name /Library/MobileSubstrate/DynamicLibraries/Revival.dylib -framework Foundation -lobjc -lSystem -o "$file" "$tmp/tweak.o"
ldid -S "$file"
chmod 755 "$file"
deb=packages/youtube-revival313_0.1.0_iphoneos-arm.deb
dpkg-deb --root-owner-group -Zgzip -b "$root" "$deb"
dpkg-deb -c "$deb"
dpkg-deb -x "$deb" "$tmp/check"
cmp "$file" "$tmp/check/Library/MobileSubstrate/DynamicLibraries/Revival.dylib"
lipo "$file" -verify_arch armv7
otool -L "$file"
nm -u "$file"
otool -l "$file" | grep -A3 LC_VERSION_MIN_IPHONEOS | grep 'version 3.1.3'
ar t "$deb" | grep -x control.tar.gz
ar t "$deb" | grep -x data.tar.gz
