#!/bin/sh
# Builds the windowless runner: native/build_headless.sh [output, default work/headless]
cd "$(dirname "$0")" && exec ${CXX:-c++} -std=c++17 -O3 -Wall -Wno-parentheses -o "${1:-../work/headless}" headless.cpp third_party/ymfm/*.cpp
