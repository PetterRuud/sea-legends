#!/bin/sh
# Smoke, flames, splashes and splinters for "New graphics": game/data/smoke. The simulations and pictures in between go to work/smoke. Takes about half an hour.
#   sh art/smoke/make.sh <blender> [only the sheets: 1]
cd "$(dirname "$0")" || exit 1
B=$1
W=../../work/smoke
mkdir -p $W
python() { uv run -q --with numpy,scipy,OpenEXR,pillow,opencv-python-headless python "$@"; }
upto() { i=$2; while [ "$i" -le "$3" ]; do printf "$1 " "$i"; i=$((i + 1)); done; }
GUN="2 3 4 5 6 7 8 9 10 12 14 16 18 20 22 24 26 28 30 33 36 39 42 45 48 51 54 57 60 63 66 70 74 78 81 84"  # MOMENTS of new_smoke.gd
GUNS=$(echo $GUN | tr ' ' ,)
if [ -z "$2" ]; then
	# The smoke of a gun, from the side, from before and from behind.
	$B -b -P gun.py -- name=gun res=128 noise=2 nstr=.9 frames=84 lx=22 ly=15 lz=14 speed=12 out=4 wild=28 length=3.6 fade=130 heat=.5 big=1.05 sides=9 apart=3 seed=9
	export OFF="-4 -7.5 -5"
	$B -b -P light.py -- gun gun 0 $GUNS 320 24 4.5 7 1.5 22.5
	$B -b -P light.py -- gun gun 60 $GUNS 320 24 4.5 3 1.5 21.5
	$B -b -P light.py -- gun gun 290 $GUNS 320 24 4.5 2.4 1.5 22
	# An explosion.
	$B -b -P fire.py -- name=boom kind=boom res=80 frames=40 lx=18 ly=18 lz=18 speed=2 fuel=1.5 wind=0 smoke=1.5
	export OFF="-9 -9 -6.3"
	$B -b -P light.py -- boom boom 0 2:38:1 320 24 3 0 1.5 20
	$B -b -P glow.py -- boom boom 0 $(upto %d 2 37 | sed 's/ $//' | tr ' ' ,) 320 24 3 0 1.5 20 14
	# A fire on a deck.
	$B -b -P fire.py -- name=fire res=144 frames=72 burn=.32 speed=4 heat=4.5 fuel=1.3 wild=12 lx=26 shift=8 ly=9 lz=24 wind=1.4 smoke=1.6
	export OFF="-5 -4.5 -.5"
	$B -b -P light.py -- fire fire 0 37:73:1 320 24 2.5 6 11 26
	$B -b -P glow.py -- fire fire 0 $(upto %d 37 72 | sed 's/ $//' | tr ' ' ,) 320 24 2.5 6 11 26 12
	python splash.py splash_1 9 .8 11 2.6
	python splash.py splash_2 8 .9 31 2.6
	python wood.py wood 9 260 8 2.0
fi
for view in "side 0" "front 60" "away 290"; do
	set -- $view
	python sheets.py gun_$1 6 $(for k in $GUN; do printf 'gun_%d_%03d ' $2 $k; done)
done
python sheets.py boom 6 $(upto boom_0_%03d 2 37)
python sheets.py fire 6 $(upto fire_0_%03d 37 72)
python sheets.py splash_1 6 $(upto splash_1_%02d 0 23)
python sheets.py splash_2 6 $(upto splash_2_%02d 0 23)
python sheets.py splinters 4 $(upto wood_%02d 0 15)
