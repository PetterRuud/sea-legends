#!/bin/sh
# Records the original game in DOSBox-X, without anyone at the keyboard. For comparing with the port.
# usage: dosbox_capture.sh <game folder> <CD .cue> <new output folder> <seconds> [keys] [cycles]
#   keys: arguments of the DOSBox-X command AUTOTYPE, e.g. "-w 8 -p 4 esc esc enter enter" (skip the introduction, new game)
# Writes a video per screen mode and one sound file. The game folder is copied first: the game writes to it.
set -e
game=$(cd "$1" && pwd); cd_image=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
mkdir "$3"; cd "$3"; mkdir c; cp -R "$game" c/SL
{
	cat <<CONF
[sdl]
output=surface
autolock=false
[dosbox]
machine=svga_s3
memsize=16
captures=.
[cpu]
core=normal
cycles=fixed ${6:-60000}
[mixer]
rate=49716
[sblaster]
oplmode=opl3
oplrate=49716
[autoexec]
mount c c
imgmount d "$cd_image" -t iso
c:
cd sl
CONF
	[ -n "$5" ] && echo "autotype $5"
	echo "dx-capture /v /a sl.com"
} > dosbox.conf
SDL_AUDIODRIVER=dummy dosbox-x -conf dosbox.conf -fastlaunch -nogui -nomenu -exit -time-limit "$4" > log.txt 2>&1 &
emulator=$!
# DOSBox-X sometimes hangs after typing keys, and then ignores its own time limit.
waited=0
while kill -0 $emulator 2>/dev/null; do
	if [ $waited -gt $(($4 + 20)) ]; then
		kill -9 $emulator
		echo "DOSBox-X hung; try again" >&2
		exit 1
	fi
	sleep 1; waited=$((waited + 1))
done
ls *.avi
