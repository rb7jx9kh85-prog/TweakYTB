#!/bin/sh
# Read-only by default. Never writes to the phone.
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")"
if [ "$(uname -s)" != Darwin ]; then
    echo "Ce diagnostic doit être lancé sur le Mac." >&2
    exit 2
fi
if ioreg -p IOUSB -w 0 | grep -iq iphone; then
    echo "iPhone visible en USB (modèle non confirmé)"
else
    echo "iPhone non détecté par son nom dans IOUSB"
fi
if command -v ideviceinfo >/dev/null; then
    for device in $(idevice_id -l); do
        [ "$(ideviceinfo -u "$device" -k ProductType 2>/dev/null || true)" = iPhone2,1 ] || continue
        for field in ProductType ProductVersion BuildVersion CPUArchitecture; do
            value=$(ideviceinfo -u "$device" -k "$field" 2>/dev/null || true)
            printf '%s = %s\n' "$field" "${value:-inconnu}"
        done
    done
fi
for tool in python3 ffmpeg ffprobe make lipo otool ldid dpkg-deb; do
    command -v "$tool" || echo "Introuvable : $tool"
done
root=${THEOS:-"$HOME/theos"}
for item in makefiles/common.mk sdks/iPhoneOS3.1.3.sdk; do
    if [ -e "$root/$item" ]; then echo "Présent : $item"
    else echo "Non trouvé dans Theos : $item"; fi
done
interface=$(networksetup -listallhardwareports | awk '/Hardware Port: Wi-Fi/{getline;print $2;exit}')
ip=${2:-$(ipconfig getifaddr "$interface" 2>/dev/null || true)}
echo "Adresse locale proposée : ${ip:-indéterminée}"
case ${1:-diagnostic} in
    diagnostic) exit 0 ;;
    start) ;;
    *) echo "Usage : sh mac.sh [start [IPv4]]"; exit 2 ;;
esac
[ -n "$ip" ] || exit 2
config=ch.revival.youtube313.plist
python3 config.py "$ip" >/dev/null
if [ -e "$config" ]; then
    python3 config.py "$ip" | cmp -s - "$config" || {
        echo "Configuration différente, fichier préservé. Vérifier l’adresse."; exit 1;
    }
else
    (set -C; python3 config.py "$ip" > "$config")
fi
if [ ! -e media/test3130001.mp4 ]; then
    python3 prepare.py test3130001
fi
echo "Test vidéo sur le même Wi-Fi : http://$ip:4000/getvideo/test3130001"
exec python3 server.py "$ip" --public
