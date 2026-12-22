#!/bin/sh
# Builds the library Godot loads, for the system this runs on: native/build.sh
cd "$(dirname "$0")" && mkdir -p ../game/bin || exit 1
FLAGS="-std=c++17 -O3 -Wall -Wno-parentheses -fvisibility=hidden -shared"
SRC="godot.cpp third_party/ymfm/ymfm_opl.cpp third_party/ymfm/ymfm_adpcm.cpp third_party/ymfm/ymfm_pcm.cpp"
case "$(uname -s)" in
	Darwin) exec ${CXX:-c++} $FLAGS -fPIC -arch arm64 -arch x86_64 -mmacosx-version-min=11.0 -o ../game/bin/sealegends.macos.dylib $SRC ;;
	Linux) exec ${CXX:-c++} $FLAGS -fPIC -pthread -static-libstdc++ -static-libgcc -o "../game/bin/sealegends.linux.$(uname -m).so" $SRC ;;
	MINGW*|MSYS*) exec ${CXX:-g++} $FLAGS -static -D_USE_MATH_DEFINES -o ../game/bin/sealegends.windows.x86_64.dll $SRC ;;
	*) echo "unknown system" >&2; exit 1 ;;
esac
