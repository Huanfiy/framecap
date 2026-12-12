#!/usr/bin/env bash
# Exercise the installed package on an isolated X11 desktop, never the user's display.
set -euo pipefail
desktop-file-validate /usr/share/applications/local.framecap.Framecap.desktop
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
export HOME="$work" XDG_RUNTIME_DIR="$work/run" XDG_CONFIG_HOME="$work/config"
export XDG_CACHE_HOME="$work/cache" XDG_DATA_HOME="$work/data"
export XDG_SESSION_TYPE=x11 GDK_BACKEND=x11 GDK_SCALE=1 GSETTINGS_BACKEND=memory
export LIBGL_ALWAYS_SOFTWARE=1 NO_AT_BRIDGE=1 GTK_USE_PORTAL=0 GIO_USE_VFS=local
export DBUS_SYSTEM_BUS_ADDRESS="unix:path=$work/no-system-bus"
unset WAYLAND_DISPLAY SESSION_MANAGER
umask 077
mkdir -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME/framecap" "$HOME/Videos"
printf 'XDG_VIDEOS_DIR="%s/Videos"\n' "$HOME" > "$XDG_CONFIG_HOME/user-dirs.dirs"

xvfb-run -a -s '-screen 0 1280x800x24 -noreset' dbus-run-session -- bash -euo pipefail <<'SESSION'
pipewire & pw=$!
wireplumber & wp=$!
mutter --x11 --sm-disable & wm=$!
trap 'kill "$wm" "$wp" "$pw" 2>/dev/null || true; wait "$wm" "$wp" "$pw" || true' EXIT
gdbus wait --session --timeout 15 org.gnome.Mutter.ScreenCast

record() {
    echo "Testing $1"
    echo "{\"size\":[610,342],\"format\":\"$1\",\"fps\":10}" > "$XDG_CONFIG_HOME/framecap/settings.json"
    /usr/bin/framecap & app=$!
    id=$(timeout 12 xdotool search --sync --onlyvisible --class '^Framecap$' | head -1)
    sleep 0.5
    xdotool mousemove --window "$id" 311 18 click 4
    sleep 0.5
    xdotool key ctrl+alt+r
    sleep 2
    xdotool key ctrl+alt+r
    timeout 10 bash -c 'until compgen -G "$1" >/dev/null; do sleep 0.1; done' _ "$HOME/Videos/Framecap/*.${1,,}"
    file=("$HOME"/Videos/Framecap/*."${1,,}")
    # After the wheel resize, the Copy button should be visible and clickable.
    sleep 0.3
    xdotool mousemove --window "$id" 413 19 click 1
    xclip -selection clipboard -o -t text/uri-list | grep -F "file://${file[0]}"
    xdotool key alt+F4
    wait "$app"
    actual=$(ffprobe -v error -show_entries stream=codec_name,width,height -of csv=p=0 "${file[0]}")
    echo "$actual"
    test "$actual" = "$2,640,360"
    ffmpeg -nostdin -v error -xerror -i "${file[0]}" -f null -
}
record MP4 h264
record GIF gif
SESSION
