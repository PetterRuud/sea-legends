# Sea Legends

A port of the DOS game Sea Legends (1996) to current systems. It runs the code of the original game inside Godot, so you need
your own copy: the installed game folder, and the CD image for speech, cutscenes, German and French.

No files of the original game are in this repository.

## Playing

Build it as described in `docs/runtime.md`, start it, and pick the folder that holds your copy.

Keys, from the original's own README:

| Where | Key | |
|---|---|---|
| Anywhere | F10 | main menu |
| | F9 | map |
| | F7 | boatswain |
| | Tab | faster time |
| | Ctrl+X | exit the game |
| Battle | left, right | turn |
| | up, down | sails |
| | Ctrl+arrows | look around |
| | Alt | fire |
| | Space | salvo |
| | H, D, M | aim at hull, deck, masts |
| | C, S, B | balls, shrapnel, bombs |
| | Enter, Backspace | next, previous target |
| | A | attack, transfer, confirm |
| | F1-F6, F8 | views, tactical map |
| | 1-4 | information |
| | Shift+B, Shift+L | hero's boat, boat to attack a fort |
| | Esc | leave the battle |
| Fencing | left, right | step |
| | up, down | cuts |
| | diagonals on the keypad | thrusts and defence |

## Documentation

- `docs/runtime.md`: how it works, building, tests
- `docs/findings.md`: what is known about the original
- `docs/formats.md`: its files
- `docs/scripts.md`: its script language
