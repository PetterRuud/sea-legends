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

## Mistakes in the original's scripts

Corrected in memory when the game runs the script (`SCRIPTS` in `native/fixes.h`, `native/scripts.h`), always on. The files stay as they are.
Each was reproduced with the original code and checked again with the correction, except the jeweller's one.

| Script | Original | Port |
|---|---|---|
| `to_027` | Paying the governor of Tortuga: `M > TortuMoney` is the wrong way round. With 5000 coins and a debt of 1000 all is lost and 4000 are owed. With 300 the debt counts as paid and the purse holds -700 | 4000 left; or 0 left and 700 owed |
| `dnpr0121` | Owing the governor of Port Royal exactly what one has: nothing is paid | Paid |
| `mn_9_2` | Thrown out by the governor of Tortuga: the relation with France becomes -30 depending on that with England. It can stay good, or even improve | Depends on that with France |
| `_mi_5_2` | The rescued captain of the 'Hercules' (299): `cap_state_set (1)` and `cap_country_set (6)` lack the captain. They stay a prisoner, captain 1 leaves the player's service, captain 6 changes country | They join the player |
| `mp_9` | The Indian treasure is there for only 8 days, though the governor of Tortuga waits 15 and still talks of it | There for the 15 days |
| `_mi_14_1` | Refusing the offer about Oak Island leaves its mark on the map: `mark_delete` lacks the kind of mark | Removed |
| `ba8` | Maracaibo lowers the relation with Spain to -30 for the battle and leaves it there; `ba4`, `ba10` and `ba11` put it back | Put back |
| `tesh1` | A captured town keeps the people of the story away (`ScenarioNo`) until the next town is left. After a battle that begins on leaving the town (`ba4` in Caracas and others) that was too late: Port Royal and Bridgetown stood empty, and what the governor had to say was lost | Ends at sea, on the way to the next town |
| `cpranba3`, `cpbr003`, `cpbr009` | A deserter can be pardoned once the relation with England is good again. The script that offers it (`BattleProc`) goes on running after every battle. After the fight with Captain John its second run ends the game with "Duplicate Group"; later ones delete the story's waiting talks, so that the main story ends. The other two pardons (`cpranba2`, `cpranba5`) are offered again and again, even much later, and who accepts is thrown back to an early chapter | It stops: at once after the fight with Captain John, else when the story goes on |
| `ba11` | Whoever does not catch Miguel in the last battle never hears that the main story is over | The boatswain says so at sea: that he got away, with the line for coming too late (`sh_136`), or that he is dead, in our words |
| `mn_9_2` | The same after the governor of Tortuga throws the captain out | The boatswain says so, in our words |
| `ba4` | German and French: `start_battle ( 5, 20, 47060 )` instead of `( 5, 20, 470, 900 )`, so the story battle at Caracas is always fought in a storm | Fair weather, as in English |
| `rbcm1` | The innkeeper of Cumana takes 75 coins even from a player who has less and learns nothing | As in Maracaibo: the talk waits until there are 75 |
| `_sp_pir0` | A tavern guest names the captain with the number of the ship, wrong for about one ship in six | The ship's captain |
| `_sp_pir1` | The check for a ship without a captain reads a variable that is never set | Reads the right one |

Missing arguments are 0, unknown variables too, so none of these stops the game, except `cpranba3`.

Looks like a mistake but may be meant, not changed:

- `_sp_boss`: a captain can be hired without enough money; the purse then holds 0. Decided: stays.
- Pablo's talk in Santo Domingo and Santiago (`so_023`, `si_023`), one talk in Port Royal (`pr_034`) and the map for mission 2 can be missed for good. The
  story goes on without them. Decided: stays.
- `cpfree4`: who deserts after losing Sir Archibald's ship is never pardoned. Decided: stays.

The two endings without a word use the event the original has for coming too late to Havana (`event_add ( 5, 111, 134 )`, `epsea`); `StoryEnds` says why:
1 Miguel got away, 2 he is dead, 3 Tortuga. What the boatswain says in our words is in `native/scripts.h`, in the three languages.

Never used: `fba1` to `fba19` (one has a position far off the map), `boatsw0`, `tbto1`, `teto1`, the missions 16 and 18, and the talks `br_006_1`,
`ne_104`, `an_104`, `pr_104`, `pr_014`, `sh_023`, `be_051`, `_mi_11_2`.
