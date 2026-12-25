# Sea Legends

A port of the DOS game Sea Legends (1996) to current systems. It runs the code of the original game inside Godot, so you need
your own copy: the installed game folder, and the CD image for speech, cutscenes, German and French.

No files of the original game are in this repository.

## Playing

Start the app and pick the folder that holds your copy. It only asks the first time. There are apps for macOS, Windows and Linux: every
push builds them, as artifacts `SeaLegends-macos`, `-windows` and `-linux` of the workflow run. They hold no files of the original. They
are not signed by a known developer, so a Mac that downloaded the app wants you to allow it once, in System Settings, Privacy & Security.
To build it yourself, see `docs/runtime.md`.

The start screen shows which version you have. When there is a newer one it says so, and can put it in and start again. For this it asks GitHub
when the start screen opens; you can turn that off in the settings.

The port adds these. The game itself plays as in the original, except for the changes below.

| Key | Controller | |
|---|---|---|
| F12 | Start | port menu: settings, keys, quick save and load, quit |
| Ctrl+H | | the keys, for where you are in the game |
| Ctrl+F | hold right trigger | fast-forward, four times the speed, without sound |
| Ctrl+S, Ctrl+L | | quick save and load, anywhere. Off until you turn on "Save anywhere": the original only saves in a church |
| Alt+Enter | | full screen |

The settings also have the volume, subtitles for the cartoons (the words the original shows on a computer without digital sound), the
picture (sharp, smooth, enhanced or repainted), a fill for the sides of a wide screen, skipping the introduction, and other keys. The game
draws a new picture each time your screen shows one; with the frame rate at "60" it draws no more than 60 a second, which saves heat and battery on a faster screen. The
picture keeps its shape, 4:3, and is as large as the screen allows; only sea battles, and sword fights with "New graphics", use the whole width of a wide screen. Moving a letter
key also affects typing the name of a saved game.

"Repainted" redraws every picture at four times its size with a small neural network, on your own graphics card. It needs Metal, Vulkan
or Direct3D 12 and a reasonably fast card; otherwise the port says so and shows "Enhanced". While most of the picture moves in a scene, as in
a fade, you also see "Enhanced".

Changes to the game. Each can be turned off in the settings:

- **New graphics** (off unless you turn it on). The menu icons, the arrows and the button to the sea are made
  anew. The ten icons with people show the original's people, repainted and dressed as in the original's icons; your computer makes them
  once, a few seconds after the first start.
  The text in menus, lists and conversations is written in a real font, Josefin Slab. Text you can click turns golden when the pointer is over it.
  The pages of the menus are a new board of polished wood with a gold chain, in sharp detail up to 4K, and so are the boxes, their buttons and scroll bars. The
  small pictures of ships and towns have a new frame.
  The people of the towns, rooms and the deck, and their portraits, are repainted from the original's pictures, and the portraits have a
  new frame. Your own graphics card does this when you meet someone, with a small neural network. If it cannot, you see the original's
  people.
  The towns, rooms and the deck behind them are made sharp in the same way, with the new sky, the light of the hour, and lit windows and
  candles at night.
  In sea battles the ship and its guns are painted anew, as wide as the screen. It shows damage in six states, and
  lost guns, as the original's does. You also see the guns at the bow and the stern, which the original has but never shows.
  The sky and the sea of battles and voyages are new too, with the hour and the weather of the game: sunrise, day, sunset, a night with
  moon and stars, and storms with lightning and rain. On a voyage the days go by. The waves are the original's, so ships ride on them as before.
  Sea, ships and land move as smoothly as your screen can show; the original makes eight pictures a second there. The game itself keeps its pace.
  All ten classes of ships are models now, as long and high as the original's, with its masts, sails, colours and flags. They lose sails and
  masts as they are damaged, and sink. At night the lanterns burn, on other ships and at your own stern.
  Coasts have beaches, shallow water, palms, woods and mountains, with the houses and forts where the original has them, and
  rowing boats have a crew that rows.
  Sword fights are as wide as the screen, on your own deck, in a town or in the jungle. The two are repainted from the original's pictures, which your
  graphics card does once, in the background, in about five minutes; from then on they move smoothly.
  Guns flash and smoke, shots throw up water or splinters, and ships burn and blow up, all in the light of the hour. What
  is where, and when, is as in the original; smoke goes with its wind. Broken pieces swim on the waves until they sink, and oars leave a
  little foam.
  The instruments of a battle and the messages are drawn sharp on wood and brass, a little smaller and in the corners of
  the wide picture, with the same numbers as before. The faces are the original's, repainted. All mouse pointers are drawn
  new as well.
  The map of a battle (F8) is new too and fills a wide screen: coasts, hills and four depths of water in the original's colours, and our own
  ships, forts and houses from above.
  The cartoons are your own, made sharp by your graphics card. The book of the introduction has new paper, covers, maps and ships, and
  its words and the credits are written in a real script, Felipa. A few spelling mistakes in the German and French words are corrected.
  The treasure maps are drawn anew with pen and ink on old paper. Everything on them is where the original has it, so they lead to the same places.
  The map of the sea, the chart of a voyage, letters, the ship's log and the book at the start are drawn anew and fill a wide window. Towns,
  ships and flags lie where the original has them.
- **Wide sea battles.** On a wide screen or window you see more sky, sea, land and ships to the left and right. The middle is as in the
  original, with the instruments where they were. Towns and menus stay 4:3, and so do the maps and sword fights of the original;
  with "New graphics" those are wide too.
- **Price notebook.** The game remembers the prices you have seen in each town and when. The list of towns for one kind of goods (the eye on
  the goods in a shop, then click) shows them, best place to sell first. "Trade Info" has a new line, "All prices": where each kind of goods
  was cheapest and where it sold best. The notes are part of the saved game.
- **Crew and Pay.** A new line in your captain's list. Its page shows how long the food lasts, what the crew is owed and for how long, the
  pay of this month so far, how many men and captains you have, and whether your leadership rises or falls, and why.
- **Days left for the Indian treasure.** The governor of Tortuga waits 15 days for it. The label of its flag on the sea map counts them, and
  your boatswain reminds you when three are left, unless you are already on your way back.
- **Autosave** (off unless you turn it on). The last three are kept. One is made when you reach a town, set sail or quit, and when you enter
  a room if the last one is five minutes old. Load them from the port menu.
- **Speech and effects without hiss** (off unless you turn it on). They are recorded at 11 kHz; playing them the old way adds noise above that,
  which this takes away. Music stays as it is.
- **Large fleets find new crew.** In the original no town offers anyone once the men on all your ships outnumber your leadership.
- **Mistakes of the original corrected.** Shots no longer fly through the bow of a ship, beaten captains become
  prisoners whatever their name, "nearest friendly town" is a friendly one, and more: `docs/bugs.md` and `docs/scripts.md`.
- **Ships do not get stuck.** In the original a ship that touches another one stops, whichever way it is steered, so after boarding you hardly got away, and
  fleets ended in a heap. Now ships slide along each other and off, and captains give way to those they are not at war with. Ramming and boarding stay.
- **Mistakes that change how hard battles are** (off unless you turn it on). Your crews learn from battles, opponents also aim at your sails and guns, enemy fleets on the
  hardest level do not shrink when you are strong, and a few more.
- **Trade of other ships corrected** (off unless you turn it on). They look at what a town really needs. Prices then differ more from town to
  town, so trading pays better than in the original.

Controller:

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

Keys of the game, from the original's own README. They can be moved in the settings:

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

## Documentation

- `docs/runtime.md`: how it works, building, tests
- `docs/findings.md`: what is known about the original
- `docs/formats.md`: its files
- `docs/bugs.md`: mistakes in its code and what was done about them
- `docs/scripts.md`: its script language
