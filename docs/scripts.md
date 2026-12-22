# Game scripts

Towns, rooms, dialogue and story events are plain-text scripts inside `SCENPRG`, `ROOM`,
`DIALOG0`, `SCENAR0` and `LANDPRG`. The original interpreter is at 0x52000-0x54c10; the port is
`game/src/script_runner.gd`.

## Language

- Blanks: space, tab, CR, LF. Comments run from `//` or `;` to CR LF. A script ends at byte 0 or 0x1A.
- Names use letters, digits and `_`, ignore case, and are stored cut to 30 characters.
- Values are 32-bit integers. Unknown variables read as 0. `x[expr]` is just the variable `x` + number.
- Operators, tightest first: `* /`, `+ -`, `< <= == != >= >`, `& &&`, `| ||`. Equal ones go left to right.
  `&&` and `||` are bitwise and never skip their right side. There is no `!` or `%`.
- Unary minus applies to the next value only: `-(a+b)` means `(-a)+b`.
- Calls take up to 6 arguments: expressions or `"text"` without escapes.

| Statement | Meaning |
|---|---|
| `name = expr`, `name[expr] = expr` | assign a number |
| `name(...)` | call a builtin (names in `symbols/script_builtins.csv`) |
| `IF expr ... END` | nested allowed, no ELSE; `;` comments are *not* recognised while skipping |
| `label:` | label; the game is told each time one is passed |
| `GOTO label` | first such label in the script |
| `UPTO label` / `DOWNTO label` | nearest such label before / after this point |
| `"text"` | shown to the player |

In a text, blanks collapse to one space and byte 0xFE starts a value: a text variable, or an
expression optionally closed by another 0xFE.

## Checked against the original

`tools/script_oracle.py` runs the original machine code in an emulator and records every builtin
call, label and text; `game/tests/scripts.gd` replays the scripts in the port. Builtins return made-up
numbers in both, so this checks the language, not the builtins.

    uv run --with unicorn tools/script_oracle.py work/sl.elf work/real.json work/res/{ROOM,SCENPRG,SCENAR0,DIALOG0,LANDPRG}
    uv run --with unicorn tools/script_oracle.py work/sl.elf work/fuzz.json --fuzz 3000
    godot --headless --path game -s tests/scripts.gd -- "$PWD/work/real.json" "$PWD/work/fuzz.json"

Each script is recorded with two sets of starting values and stopped after 150 events.

Deliberate differences, none of which a shipped script triggers in these runs:

- `x[1] = y[2]` assigns to the wrong variable in the original (both names share one buffer).
- Arithmetic on texts works on memory addresses in the original; the port reports an error.
- Division by zero and `-function()` crash the original; `script_runner.gd` reports an error.
- After a malformed value in a text the original's error state lingers; the port carries on.
- Error positions can differ.

The game itself runs the original interpreter, with one change (`DIVISION` in `native/fixes.h`): division by zero leaves the number as it
is instead of ending the game. `-function()` still ends it; no shipped script has one.
