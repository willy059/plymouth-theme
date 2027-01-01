#!/bin/bash
# Show a Plymouth theme directly on the screen, as at boot, then come back.
# Run it from a desktop terminal:  ./test.sh [theme] [seconds]
theme=${1:-sakura-long}
seconds=${2:-3}
[ "$(id -u)" = 0 ] || exec sudo "$0" "$@"
[ -d "/usr/share/plymouth/themes/$theme" ] || { echo "Theme not found: $theme"; exit 1; }
plymouth --ping && { echo "Plymouth is already running"; exit 1; }
start=$(fgconsole)
# Plymouth takes the screen when the console changes, so use an unused one.
console=8
[ "$start" = 8 ] && console=9
unset DISPLAY WAYLAND_DISPLAY
finish() {
  timeout 10 plymouth quit
  sleep 0.5
  [ "$(fgconsole)" = "$start" ] || chvt "$start"
}
trap finish EXIT
trap 'exit 130' INT TERM HUP
plymouthd --tty="/dev/tty$console" --mode=boot --no-boot-log \
  --kernel-command-line="splash plymouth.splash=$theme" || exit 1
timeout 5 plymouth show-splash
sleep "$seconds"
