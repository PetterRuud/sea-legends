#!/bin/sh
# Rebuild work/sl.elf, import it into work/ghidra with the Watcom convention, export work/decomp/sl.c
# Override GHIDRA_INSTALL_DIR and JAVA_HOME as needed.
set -e
cd "$(dirname "$0")/../.."
: "${GHIDRA_INSTALL_DIR:=$HOME/Applications/ghidra_12.1.2_PUBLIC}"
: "${JAVA_HOME:=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home}"
export JAVA_HOME
mkdir -p work/ghidra work/decomp
python3 -I tools/le2elf.py original/SeaLegen/SL/SL.COD work/sl.elf
"$GHIDRA_INSTALL_DIR/support/analyzeHeadless" "$PWD/work/ghidra" sl -import "$PWD/work/sl.elf" -overwrite \
  -scriptPath "$PWD/tools/ghidra" -postScript WatcomSetup.java "$PWD/symbols/script_builtins.csv" "$PWD/symbols/library.csv" "$PWD/work/decomp" \
  > work/ghidra/log.txt 2>&1 || { tail -30 work/ghidra/log.txt; exit 1; }
grep -E 'RESULT|NOFUNC|ERROR|Exception|error:' work/ghidra/log.txt || true
