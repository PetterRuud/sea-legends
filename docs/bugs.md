# Mistakes in the original's compiled code

Found by reading the code, see issue #32. Corrected in memory while the game runs; the player's files stay as they are. Simple ones are other
bytes (`BUGS` in `native/fixes.h`); the rest are `native/repairs.h`, which puts `int 0xf7` in the place of a few instructions, does their work
corrected and goes on after them. `native/fixes.h` and `native/repairs.h` leave the code alone if it is not what they were made for. Mistakes in
the scripts are in `scripts.md`.

"Tested": the original's function gave the wrong result with set-up values, and the right one afterwards. Otherwise it was read in the code only.

## Always on

| Address | Original | Port | |
|---|---|---|---|
| `0x2bf97` | Shots: a rough first test takes "hits the front" for "misses", so shots fly through the bow of ships and parts of forts | The exact test after it decides | tested |
| `0x4db58` | A beaten captain is not taken prisoner if the name has a U, n or k as 1st, 2nd or 3rd letter (Enrique, Andres, Anthony ...) | Only "Unknown" is left out | tested |
| `0x39c5d`, `0x39d2a` | Without battles the skill of gunners and fighters falls below 0; from -10 on the guns are not loaded again | Not below 0 | tested |
| `0x40d88`, `0x41448`, `0x41a6b` and the lines that print | "Nearest friendly town" shows the nearest town, which is hostile, or is missing; on the page of shipyards always missing | The nearest friendly one | tested, not the shipyards |
| `0x458d4` | Dismissed men get their part of the pay owed, but it stays owed | The debt falls by what was paid | tested |
| `0x61ef2` | The sea map holds 32 marks. Battles fill it, then places of missions are left out silently | The oldest mark of a battle makes room | tested |
| `0x3f814` | Ship's log: after "Restart Game" the size of the old log is still believed, and lines are written behind the new one | Its real size | tested |
| `0x3a179` | When the food runs low, the later ships of a fleet keep theirs | All of it is shared | tested |
| `0x208eb`, `0x2095c` | A ship taken by a boat belongs to nobody, and its captain disappears | It is yours, with half of the men from the boat, and the captain your prisoner | tested |
| `0x5155b` | "We can not escape!", then a treasure ends the battle: the ships that could not escape are lost | They stay | |
| `0x51f93` | Your last ship is lost and you leave the battle with Esc before it ends by itself (about 10 s): no "game over", the story goes on without a ship, and at the next hour the game quits to DOS with "No ships in create_fleet" | The game is over, as without Esc | tested |
| `0x4733f`, `0x47446` | Repairs sell a sail too many when the damage divides evenly | Rounded up | |
| `0x46ed4`, `0x4728d` | Free repairs in a captured town are refused with 0 coins | Allowed | |
| `0x6e68f`-`0x6e6e9` | Whether forts are damaged: large ones are counted several times, so the rumour of an attack comes too late | Counted once | tested |
| `0x6be21`, `0x6bd4c` | A captured town hides part of its goods, but not in Tortuga's third shop | In all shops | |
| `0x42017` | "Nearest friendly town:" with nothing after it if no town is known | "No info available yet." | |
| `0x7478c`, `0x769dd` | Leaving a room ends its waiting talks. Three that the main story needs wait for a click on the person: the governor of Tortuga after the treasure (`to_026`), the prison of Belize (`be_042`) and the captain on the square of Antigua (`an_047`). Leave without it and the story cannot go on | They wait until they have been held | tested |
| `0x7478c` | The governor's room of a captured town, all rooms in Bridgetown and Port Royal: the people of the story are kept away, but leaving the room still ends their talks unheard (as in Curaçao at war with the Dutch, `cr_122`) | They wait for the next visit | tested |

## Setting "Correct mistakes that change how hard battles are", off by default

| Address | Original | Port |
|---|---|---|
| `0x29806`-`0x2995b` | Opponents never decide to aim at guns or sails: each side's share is rounded down to 0 | They compare as meant |
| `0xcd230` | Hardest level: once you are strong (15) enemy fleets become smaller; the last number of a table is missing | 0.41 after 0.38, 0.39, 0.40; the number is a guess |
| `0x29ffa` | The leader of an enemy fleet takes `dx + dy` for both parts of the distance: 0 along a diagonal, where you are ignored | The distance |
| `0x2558a` | The captain of a ship that surrenders stays on it | Your prisoner, as when it is boarded |
| `0x3a35a`-`0x3a3fe` | The crew learns nothing from a battle itself: divided by 100 before multiplying | Learns 0-50 % of what is missing, by result and capture |
| `0x71493` | You start a duel at full strength however wounded | A fifth of your health, like the opponent |

In a gun battle of 161 hits 22 were ones that the original would have let through (`0x2bf97`). With this setting opponents were seen to choose
the guns, and a duel at health 30 began with strength 6 instead of 20. Aiming at sails and a surrender were not seen in play.

Crews that learn make battles easier from one to the next, since only yours do: gunners at 40 are at 61 after a battle won and at 98 after ten.

## Setting "Ships do not get stuck", on by default

`native/contact.h`. In a battle each ship tells the others eight times a second where it is, and who has another one's centre line across its deck answers.

| Address | Original | Port |
|---|---|---|
| `0x1f58c` | Who sails forward into another ship gets half the speed and 4 less, in every step and whichever way it goes. Below -1 the rudder does nothing and the wind turns the bow back. So the bow stays in the side of a ship just boarded | Only the part of the way that goes into the other ship is stopped, never past 0. Along its side and away from it a ship sails on; the rudder turns it 2/1000 more per step, and captains slide off by themselves |
| | Only a ship that sails forward is pushed off one of the same nation, by a part of the distance | Both, by the shortest way, but not onto the ground |
| | A touch with the bow always does damage | Only when more than half of the way goes into the other ship, by that part |
| `0x26043` | A captain of the computer looks 4 steps ahead (half a second), and another ship near by hardly counts | Who would run into a ship it is not at war with in the next 64 steps turns to the side that is free for longer, unless there is a coast |

Measured in the original and with this, each time for 20 minutes: in a battle of five ships of three nations they touched for 35 % and 4 % of the
time and lay stuck for 19 % and 1 %; in one with two ships of a fleet 13 % and 1 %, 9 % and 0 %. With the bow in the side of a ship just taken and the rudder
to the right, the own ship was still there after 30 seconds, and free after about ten. Of 192 meetings at random 46 ended in boarding, and 43 with this.

## Setting "Correct the trade of other ships", off by default

| Address | Original | Port |
|---|---|---|
| `0x6c059` | What a town needs is read from another town's shop | From its own |

The game was balanced with this mistake. Measured over two years without the player: 7.7 instead of 11.7 merchants set out each day, the
highest price of a kind of goods is 53 % above the lowest instead of 37 %, and 2 % of the goods are sold out instead of 0.1 %.

## Not changed

- A captain can be hired in a tavern without enough money (`_sp_boss`): the purse then holds 0. Decided to stay as in the original.
- Leadership does not rise in port (`0x399d4`): the daily update works out one more, but stores the old number. Decided to stay as in the original.
- The boatswain takes on as many men as you can lead, but all others who were waiting in the town are gone too (`0x3b810`). It may be meant.
