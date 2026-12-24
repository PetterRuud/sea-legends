#!/bin/sh
# Builds the windowless runner: native/build_headless.sh [output, default work/headless]
# To look for mistakes with memory: CXXFLAGS="-g -fsanitize=address,undefined" native/build_headless.sh work/headless_checked
cd "$(dirname "$0")" && exec ${CXX:-c++} -std=c++17 -O3 -Wall -Wno-parentheses $CXXFLAGS -o "${1:-../work/headless}" headless.cpp third_party/ymfm/*.cpp
