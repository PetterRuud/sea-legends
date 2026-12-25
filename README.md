<p align="center"><img src="game/data/ui/logo.webp" width="420" alt="Sea Legends"></p>

<p align="center">The pirate game of 1996, on the computers of today.<br>macOS, Windows and Linux</p>

![A pirate ship burns in the evening, seen from the gun deck](docs/images/battle.jpg)

Sea Legends is a DOS game about a captain in the Caribbean of the 17th century: trade between twenty towns, sword fights, treasure maps, a story, and
sea battles in 3D. This port runs the code of the original inside [Godot](https://godotengine.org), without DOSBox. It plays as it did then, with
its mistakes corrected, and with new graphics for those who want them.

**You need your own copy of the original game.** No files of it are in this repository or in the apps.

## Get the original

- Buy it on [Steam](https://store.steampowered.com/app/1373770/Sea_Legends/)
- Buy it on [GOG](https://www.gog.com/en/game/sea_legends)
- Free on [archive.org](https://archive.org/details/msdos_Sea_Legends_1996), with the CD. The
  [manual](https://archive.org/details/sea-legends-pc-manual-1995) is there too

The port was made and tested with the files that archive.org has. The copies of Steam and GOG have not been tried yet. If the start window says "This copy
cannot be used", please open an issue with what it lists.

The game folder is enough to play. Speech, cutscenes, German and French are on the CD, so for these your copy must also have the CD image.

## Play

1. Get the app for your system. There is no release yet: every push builds the apps, as `SeaLegends-macos`, `-windows` and `-linux` in the
   [workflow runs](../../actions/workflows/build.yml), for those signed in to GitHub. Or [build it yourself](DEVELOPMENT.md).
2. Start it and choose the folder that holds your copy. It only asks the first time, and it only reads there: saved games go to a folder of their own.
3. Press Play.

The Mac app of a release is signed and checked by Apple. One from the workflow runs is not: allow it once, in System Settings, Privacy & Security.

When there is a newer version the start window says so, and can put it in and start again. For this it asks GitHub when it opens; you can turn that off
in the settings.

<p align="center">
<img src="docs/images/start.jpg" width="330" alt="The start window">
<img src="docs/images/settings.jpg" width="330" alt="The settings">
</p>

## New graphics

One switch in the settings, off until you turn it on. The pictures of the game on this page are made with it. The game itself stays the same: what is where, and
when, is as in the original.

| ![A damaged ship off a Spanish town](docs/images/coast.jpg) | ![A Spanish fort on the beach](docs/images/fort.jpg) |
|---|---|
| Coasts with towns, palms and shallow water | Forts where the original has them |
| ![A voyage in the evening](docs/images/voyage.jpg) | ![The bow in a storm](docs/images/storm.jpg) |
| Voyages through day and night | Storms with rain and lightning |
| ![A ship at night with its lanterns lit](docs/images/night.jpg) | ![The map of the Caribbean Sea](docs/images/map.jpg) |
| Lanterns and stars | Maps drawn anew |

- Battles, voyages and sword fights fill a wide screen, as smoothly as it can show them. The original makes eight pictures a second at sea.
- All ten classes of ships are models. They lose sails and masts, burn, blow up and sink.
- Towns, rooms, people and cartoons are your own copy's, repainted by your graphics card while you play.
- Menus, icons, letters, books and treasure maps are drawn anew, and the text is written in real fonts.

## What else is new

On from the start, and each can be turned off:

- **Wide sea battles**, with the original's graphics too.
- **Price notebook**: the game remembers the prices you have seen in each town, and when.
- **Crew and Pay**: how long the food lasts, what the crew is owed, and why your leadership rises or falls.
- **Days left for the Indian treasure**, on the sea map and from your boatswain.
- **Large fleets find new crew**, which the original refuses them.
- **Ships do not get stuck** when they touch. They slide off each other, and captains give way.

Off until you turn it on:

- **Save anywhere** with quick save and load, and **autosave**. The original only saves in a church.
- **Speech and effects without hiss**, and **subtitles** for the cartoons.
- **Difficulty of battles** and **trade of other ships**, which correct mistakes that make the game easier or harder.
- **Smooth, enhanced or repainted** pictures in the original's graphics.

Many mistakes of the original are corrected for everybody. The whole list, with every detail: [docs/changes.md](docs/changes.md).

## Keys

Added by the port:

| Key | Controller | |
|---|---|---|
| F12 | Start | port menu: settings, keys, quick save and load, quit |
| Ctrl+H | | the keys, for where you are in the game |
| Ctrl+F | hold right trigger | fast-forward, four times the speed, without sound |
| Ctrl+S, Ctrl+L | | quick save and load, anywhere. Off until you turn on "Save anywhere": the original only saves in a church |
| Alt+Enter | | full screen |

Moving a letter key in the settings also affects typing the name of a saved game.

<details>
<summary><b>Controller</b></summary>

| | Towns, ship, map | Battle | Fencing |
|---|---|---|---|
| Left stick | pointer | steer, sails | step, cuts, thrusts |
| Right stick | | look around; press for the next view | |
| A | click | fire | |
| B | Esc | salvo | |
| X | Enter | attack, confirm | |
| Y | map | tactical map | |
| Shoulders | boatswain, main menu | previous, next target | |
| D-pad | arrow keys | up hull, left masts, right deck; down: next kind of shot | same as the stick |
| Back | Esc | leave the battle | Esc |

</details>

<details>
<summary><b>Keys of the game</b>, from the original's own README. They can be moved in the settings</summary>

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
| | hold 1, 2, 3, 4 | wind and speed, your ship, the target, depth of the water; with Ctrl they stay |
| | Shift+B, Shift+L | hero's boat, boat to attack a fort |
| | Esc | leave the battle |
| Fencing | left, right | step forward, step back |
| | up, down | cuts |
| | diagonals on the keypad | 7, 1: upper and lower thrust; 9, 3: upper and lower guard |
| | Q W E, A D, Z X C | added by the port: the same eight directions without a keypad |

</details>

## More

- [DEVELOPMENT.md](DEVELOPMENT.md): building, tests, releases, and how the port is put together
- [docs/changes.md](docs/changes.md): everything that is different from the original
- [docs/bugs.md](docs/bugs.md): mistakes in the original's code and what was done about them

## Licence

The port is free software under the GNU General Public License, version 3 ([LICENSE](LICENSE)). Parts by others keep their own licences, which are
listed under "Licences" in the start window and in the `license.txt` beside the pictures, models and fonts.

Sea Legends and its files belong to their owners and are not covered by this. The port is made by a player and has nothing to do with them.
