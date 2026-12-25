# How the port works

The player's own `SL.COD` is loaded and run by an x86 interpreter. Around it is just enough of a DOS PC.

| File in `native/` | Part |
|---|---|
| `cpu.h` | 32-bit and 16-bit x86 with x87 |
| `blocks.h` | the fast way through the program, and the end of waiting |
| `le.h` | loads the DOS/4GW program (at its own address + 0x400000) |
| `machine.h` | DOS, DPMI, VGA and VESA, keyboard, mouse, timer |
| `files.h` | drives: C: is the install with a writable folder on top, D: is the CD image or folder |
| `sound.h` | Sound Blaster 16 and OPL3 (chip emulation: ymfm, BSD licence). The game's own drivers run on it |
| `state.h` | reads and writes the state of the whole machine |
| `player.h` | runs the machine in a thread; fast-forward |
| `same.h` | tells whether what goes with a picture is as it was |
| `godot.cpp` | the Godot class |
| `wide.h` | wide sea battles, and what "New graphics" leaves out of the world |
| `motion.h` | the eye, the waves and the ships between two steps of the game, for "New graphics" |
| `land.h` | the ground of the new land |
| `battle_map.h` | the map of a battle, for "New graphics" |
| `icons.h`, `texts.h`, `people.h` | take the menu icons, the text and the people out of the picture for "New graphics" |
| `pages.h` | finds the wooden pages and boxes of the menus in it |
| `hover.h` | tells which text that can be clicked is under the pointer, for "New graphics" |
| `duel.h` | the numbers of a sword fight instead of its picture, for "New graphics" |
| `fencers.h` | takes the blade out of a painted fighter and works out the round forms |
| `places.h` | recognises the towns and rooms in the picture, for new ones |
| `papers.h` | finds the papers and maps that fill the screen, and takes the chart of a voyage out of the picture, for "New graphics" |
| `films.h` | reads the cartoons ahead, for new pictures and subtitles |
| `notes.h` | the price notebook |
| `crew.h` | the page "Crew and Pay" |
| `deadline.h` | the days left for the Indian treasure |
| `fixes.h`, `repairs.h` | corrections of the original, see `bugs.md` |
| `contact.h` | ships that touch each other, or would soon |
| `pen.h` | text and icons on the original's pages, for these two |
| `moments.h` | tells when a town, a battle or a room begins, for the autosave |
| `scripts.h` | corrects mistakes in the scripts of the original as it runs them |
| `headless.cpp` | runs without a window from a list of steps, for tests |

The install and the CD are only read. Saves and the changed `SL.COM` go to a folder of their own.

## Speed
The game's thread must do little, above all while the game only waits, and still do every instruction and every interrupt at the same moment.

- `Cpu::step()` does one instruction and is the measure of what is right. `blocks.h` decodes runs of up to 32 instructions once and keeps, for each, the function made for its size and operands.
  Flags are only worked out when somebody asks for them. Ports, interrupts and real mode are still done by `step()`. The bytes of a block are compared again after each interrupt, because hooks change code.
- The game waits by going round and round: it asks for messages, or reads the clock. When it comes back to a place with the same registers, `Cpu::run` watches the next round. If that leaves the
  memory, the registers and the flags as they were, and reads nothing that depends on the time, all later rounds do too: they are only counted, until an interrupt or the clock in memory changes something.
  `catch_up()` then does what is left of the last round. A write below 1 MB or to the screen, or any port, ends the counting: sound is read from there.
- Voyages wait for the display at port `0x3da` for every colour they set. `Machine::steady` says how long the port stays the same, and `Cpu::poll` does that many rounds at once.
- A picture is looked at every 8 ms of the game and handed on when the pixels or anything that goes with them is another one (`same.h`), then three times more, because `new_pointers.gd` counts pictures,
  and four times a second. Only rows with other pixels are turned into colours again.
- After a change here: `cpu_test <count>` runs random programs both ways (see Tests). Whole games were compared too, with random keys, settings, saves and loads: 752 saved states, with the whole
  state of the machine, the sound and the pictures the same at every moment.

## The graphics card
"New graphics" has more pictures than a graphics card should hold, and every picture of the screen must be ready in 8 ms. So:

- With the setting off nothing of it is there. With it, each screen has only its own: what is not needed goes after some seconds (`REST`, `KEEP`, `SEA_STAYS`). All of the
  sea (`_open_sea` in `game.gd`: sky, land, ships, smoke, decks) is there at sea and where that is near: at the map of the sea and beside the boatswain
  (`NewPapers.leads_to_sea`). When a saved moment at sea is loaded, the game waits until all is read (`_take_picture`).
- Large files are read by `Files` (`files.gd`), one after the other, in a thread of its own. The engine (4.8) keeps a buffer for each large picture that is brought to the card at
  the same time, for ever, so pictures made by other threads go through `Files.upload` and there are only two such buffers. It also keeps for ever what a task of its
  `WorkerThreadPool` reads with `load()`: tasks must use `Files.read` only for what stays anyway. Shaders must not go through `Files`: for one with an `#include`, `load()` waits
  there until the main thread goes on, which may be waiting for a task that wants to use `Files.upload`, and everything would stand still.
- On macOS the engine takes memory in blocks of 128 MB and gives a block back when nothing is left in it, so after a large screen little came back. `godot.cpp` sets
  `GODOT_MTL_SYNC_MODE=none` before the engine starts drawing: then each picture has its own memory. The engine cannot measure the time of the graphics card in that mode:
  set the variable to `barriers` for that.
- Pictures with import mode 4 (Basis Universal) stay compressed on the card: ASTC on a Mac, BC7 on Windows and Linux. Only those where the difference cannot be seen at 100%: not the sky, whose
  soft colours would get steps, not the instruments and the boards of the menus. (In the buffers above they need as much as the others.) Both sides must be a multiple of 4, or the engine doubles a row in the middle: `art/deck.py` adds
  one below.
- The pictures of the ships and of the land (`SubViewport`) are 64x64 while nobody sees them.
- Nothing may ask the card for anything (`get_image`, `surface_get_arrays`): everything waits for it. Only the curtain does (below), once each time it closes. So the places of the lanterns are written down in
  `new_ships.gd`.
- Shaders are only compiled when they are first used. `game.gd` does that for all of them after the start, one every four pictures, and keeps them. What the card itself needs
  for them is made in the background, but only once something is there that uses them, and the first picture waits for it. So ships and land stand there for some pictures with a
  camera that sees nothing (`NewShips.AHEAD`), and the land is then drawn unseen, small and large, before it is shown. The engine only knows the number of samples of
  the project, so `msaa_3d` there must be that of the ships and the land.
- That is kept by the system. Only the first time ever, or after an update, it takes some seconds for the ships. Then they come once at the start, where nobody waits for
  them (`_shaders_new`), and get more time there, as the first land does (`FIRST_TIME`). To try it, start a copy of the app with another `CFBundleIdentifier`: the system keeps
  the programs for each of them apart. An empty home is not enough.
- On a Mac the engine has the system compile all variants of all shaders, 20 seconds the first time. `godot.cpp` sets `GODOT_MTL_SHADER_LOAD_STRATEGY=lazy`, as on an iPhone:
  only those that are used.

## Quick saves
A quick save is a snapshot of the whole machine: memory, processor, screen, sound card and open files. It works in the middle of
a battle or a sentence. Continuing from one gives exactly the same picture and sound as never having stopped; tested in the
introduction, a church and a sea battle. A snapshot only fits the version of the port that made it when the list in `state()`
is unchanged: change the number in its `ID` whenever that list changes. The game's own saves are not affected. At its end is a sum of all of it: a damaged file
is refused before any of it is used. Those with `ID` 1 have none and are still read.

Autosaves (`game/src/autosave.gd`) are the same, three files in turn, compressed and written on another thread. `moments.h` puts
`int 0xfb` at the start of four functions of the original (`town_process_enter`, `start_battle`, `process_room` and `sl_start_screen`) to
know when. Leaving through the original's own "Exit Game" makes none, because the game has ended by then.

## The port's own screens

Settings, port menu (F12), key help, update and licences are written on a sheet of paper (`game/src/sheet.gd`), for everyone and independent of
"New graphics". Everything on it is measured in points of the start screen; in the game the sheet is scaled with the window's height. A line of
a menu is a `text_button.gd`, a line of the settings a `setting_row.gd`. `art/sheet.py` cuts the paper out of the letter of `art/papers.py`.

`game_window.gd` has the two sizes of the window: the start screen's, small and upright, which cannot be resized, and the game's. The full screen
waits until the game starts. The start screen's painting (`game/data/ui/launcher.webp`) was made with Tripo for this port and is continued
above and below by `art/launcher.py`; the name of the game is drawn by `art/logo.py`. Nothing in them is from the original.

## Wide sea battles

The original draws a battle in two steps: the world (sky, sea, land, ships, then the deck), and the instruments and messages on top.
`wide.h` changes numbers in the code for the first step only, so that the world is drawn into a wider buffer, up to 576 pixels. It then
undoes the changes, copies the middle 320 pixels to the original's own buffer and lets it go on. The screen of the original stays
320x200; the sides are added when the port takes the picture. Things that needed care:

- The sky is four pictures of 320, one for each quarter of the horizon. The original draws two; a wide view may need a third.
- The ends of each row of the sea are angles in 1/1000 of a turn. A wide view has to round its own, so in the middle a few hundred of
  the 64,000 pixels of the sea and tilted horizon differ from the original, by about half a pixel in position.
- With the roll of the ship the original shifts columns of the picture. The same is done to the sides. Above the picture the original draws 20 more rows
  of sky (`0x1296e4`), which come into view then; they are as wide as the picture too.
- The decks are paintings of 320 (`FGROUND.RES`: bow, stern and both sides, each in six states of damage). All ten classes of
  ships have the same ones: the picture is chosen by the view and the damage only (0x2ea58), and at most three guns are drawn, on the sides only.
  Guns at the bow and the stern fire, but are never shown there: most classes have some, see below. What lies beside the paintings is put
  together while drawing, from their own parts at the spacing they have: gun ports and posts, balusters, shrouds, planks. The third gun
  is cut off in the original's picture, so the second one, which is whole, is drawn mirrored in its place. Further guns appear beside
  it when the ship has that many left.
- Each class says in its `.tmp` file where guns can stand: the first place of each side in the five bytes at 0xc5 (bow, right, stern, left, end), and from 0xca
  18 bytes for each place, of which the last two are the heaviest gun it takes (10, 20, 30, 40 for 8, 12, 16, 24 pounds; 0 is no place).
  Guns are put at the bow first, then at the stern, then on the sides in turn (0x4eec0). In a battle the five bytes are at 0x447 of the
  ship and the guns at 0x16b. Places at bow, stern and each side: Warship 2, 4, 17; Hooker 2, 0, 6; Pinnace 0, 0, 6; Galleon 0, 0, 4; Fluyt 2, 0, 7;
  Pink 0, 0, 4; Battleship 4, 4, 28 (two on each of two decks at bow and stern); Brig 2, 2, 8; Frigate 2, 2, 10; War galleon 2, 2, 8.
- With "New graphics", the decks are left out: after the world the game draws on an empty picture (colour 0), and at the end what it drew there
  (instruments, messages) is put over the world. `picture_deck` tells the view, the damage, the guns left and which pixels lie on top;
  `new_deck.gd` paints the new deck over the picture, with holes at those pixels. This works at any width, also 4:3. The pictures in
  `game/data/deck` are made by `art/deck.py` from pictures made with Tripo for this port; nothing in them is from the original. The guns
  stand square to the ship's side, as in the original: there only those beside the middle one lean, because they are seen from there.
  `art/gun_side.py` makes that one, by as much as the original's, from a gun that was painted turned. Of
  the six states of damage only one of each deck is on the graphics card; the next is read in the background and shown about 0.1 s later.
- With "New graphics", the sky and the sea are left out too, in battles and on voyages (`Sea` in `native/wide.h`). Where the sky is
  finished (0x16594) the picture is filled with one colour, 171, and while the world is drawn the 80x80 colours are that one colour too
  wherever they are sea; the land near by is among them and stays. The original draws the colours between two neighbours as well, and
  there are none between 171 and a beach (172). When the world is finished, 171 becomes 59: the instruments and messages have 171, and
  59 is only in a few portraits. In the deck views that is before the deck, from outside before the first message (0x2f5a0), which the
  original draws with the world there. So ships, land and what floats still hide each other and sink behind waves as they did, and
  every pixel that is 59 at the end is sky or sea. `picture_sea` gives those pixels, and what the game knew: the 80x80 heights, the
  place, the heading, the horizon, the roll, the hour (script variable `time_day`), the weather and lightning. `new_sky.gd` draws from
  that:
  - The sea (`shaders/sea.gdshader`) is a grid over the same heights, seen from the same place, but smooth between them. Twelve small waves,
    what they mirror, light and foam are made in the shader. Waves smaller than a pixel are left out, or the distance would flicker.
    When the eye is hardly above a wave, the grid goes on nearer to it (`nearer`), or the sky would show below the sea.
  - A snapshot made at sea has a hole where the new sea is, or the original's sea, ships and chart. After it is loaded, the last picture stays until the game has drawn a new one, half a second at most
    (`Wide::waits`, `Papers::waits`).
  - The clouds are pictures of the whole horizon, 360 x 45 degrees, for four kinds of weather, made by `art/sky.py`; nothing in them is
    from the original. They hold how much cloud there is, how far away, and how it is lit from eight places of the sun, so one picture works for
    all hours. Colours by the hour are in `new_sky.gd`.
  - The game makes about 8 steps a second in battles and on voyages, and one picture of each. `native/motion.h` keeps the last three and makes
    a smooth curve through them (a quadratic B-spline) for every picture of the screen: `picture_motion` gives the same numbers as `picture_sea`,
    the heights and the ships, about 0.2 s behind the game. The course is a whole number of 1/1000 turn, so its corners are rounded too.
    Ships are placed in the world, not in the picture. The heights only shift when the eye reaches the next place, and repeat after 80.
    Another view, a loaded game or a jump is shown at once. What happens (shots, hits, smoke, damage, instruments) comes with the step itself.
  - The original decides about day, dawn, dusk, night and storm (0x14e454) when a battle or voyage begins, and changes only the palette.
    Here the light goes on: an hour in five minutes in battles, but not into the next hour of the game; on voyages an hour in 0.7 s, behind
    the clock of the game, which runs through a day in three.
  - What else could be left of the original's world is shown in the colours of the day (the first palette in the player's own
    `BATTLE.RES`) times the new light. With everything below, nothing is.
- With "New graphics", the ships are left out too, and their flags (0x8bba1 and 0x1d854, `Ship` in `native/wide.h`). `picture_ships` tells of
  each, from far to near: class, country, damage as the original counts it (0x1d334), hull, place from the eye and where its bow points.
  `new_ships.gd` shows a model there:
  - The game keeps where the eye sees each thing, but works that out before the eye moves and turns in a step, and the sea after it. So ships jumped
    up to 2 degrees to the side against the sea when the own ship began or stopped to turn. `see` in `native/wide.h` works it out anew
    from the eye that the sea is seen from, for ships, boats, smoke, shots and pieces.
  - The original draws a ship as large as if it were at half its distance on the sea. So on the new sea it stands twice as far away, and has
    its true size there: a place of the map is 16.2 m, a frigate 47 m long.
  - It is seen as if one looked straight at it, as the original's pictures are, so the shaders write `POSITION` themselves
    (`shaders/ship.gdshaderinc`). All models are in one small world of their own, 160 m apart, with one sun and its shadows, and that picture
    is laid over the sea (`shaders/ships.gdshader`), with what the water mirrors.
  - The hull ends where the waves are, from the same heights as the sea. As in the original, waves nearer than half the way hide it.
  - What still floats from the original: the library compares the picture before each ship with the finished one, so each pixel knows how many ships are behind it.
  - The models are made by `art/ships.py` in Blender. Each class has a hull and pictures of its own, made with Tripo from drawings of a hull
    that we built by number after what the original's ships have: length, height, the line of the rail, ports, windows, galleries and paint.
    Masts, sails and ropes are made by number there. The red of a corner's colour is the damage at which that part is gone. `art/ships_paint.py`
    makes canvas and flags. Nothing in them is from the original.
- With "New graphics", smoke, shots, splashes, hits, fires and explosions are left out too (`Effect` in `native/wide.h`). `picture_effects` tells
  of each: kind, age in steps of the game (1/8 s), place from the eye, the way of a ball and the picture of a fire. `picture_sea` has the wind.
  `new_smoke.gd` shows something new there, in the small world of the ships:
  - Between two steps everything moves on by itself, as fast as the game moves it. The game's objects are not changed.
  - Smoke, dust and splashes go on for up to two seconds after the original's object is gone, so they can fade away.
  - Smoke, flames and water are moving pictures (`game/data/smoke`), simulated and drawn in Blender or by number (`art/smoke/make.sh`); nothing in
    them is from the original. They hold how the smoke looks with light from each of six sides, so the sun of any hour can light it, and up to
    four flashes or fires nearby. A second set of pictures says how things move to the next picture, so 36 of them are smooth.
  - The original makes a cloud of black smoke every 15 steps. Here there are five in that time, from where the fire is then.
  - They have the depth of the ship they are at, a little more or less, and are drawn from far to near with the ropes and the foam of the ships.
- With "New graphics", the pieces that swim after a hit and where a ship sinks are left out too, and told with the smoke, as kind 8: which of ten, how old,
  and how fast it moves (20 units a step on the water, 0 on land, anything in the air). In the original each step of the game takes one of 200 away, so
  most are there for about 25 s and some for 2 s. `new_pieces.gd` shows ten models there (`art/pieces.py`, by number; the wood is that of the boats):
  - They swim for 20 to 30 s, whatever the game does, and sink in the last 8. There are at most 40. The game knows nothing of it, so after loading, in a
    menu and at the end of a battle only those are left that the game has itself.
  - Each lies on the waves that are drawn, in the shader (`shaders/pieces.gdshaderinc`), so they need no reading back. What is above the water is solid, what
    is below is drawn once more, blue and half seen through, and a flat picture on the water has foam and shade around it (`pieces_edge.webp` says how
    far each place is from the edge).
  - All of one kind are drawn at once. Their depth is that of the ship they are at, or between two ships.
- With "New graphics", the guns at bow and stern are to be seen (`end_guns` in `native/wide.h`). `picture_deck` tells 16 times the places the ship has
  there and a bit for each gun that is left. The game has their smoke itself. Where they stand is in `new_deck.gd`. The balusters before the outer
  ones are taken out of our paintings by `art/deck_openings.py`, in each state of damage: `openings.webp` has only the 24 pieces that differ, and the deck is
  drawn around them.
- With "New graphics", rowing boats are left out too and told with the ships, as class 10, with their age in steps instead of the damage. `new_ships.gd`
  shows an open boat of 9.4 m (`art/boats.py`, Blender) with a crew that rows. It is bent by the shader, one stroke in 8 steps of the game, which is as long as the original's four pictures take. The boat one steers is
  close to the eye in the original and cut off at the bottom of the picture; here it is at least 18 m away. Where a blade leaves the water a spot of foam
  stays on the sea and fades (`new_pieces.gd`); the original has none.
- With "New graphics", the land of battles is left out too (`Thing` in `native/wide.h`): the coast far away (0x4b132, 0x4b49b), the colours and the
  heights of the ground near by (0x11c56, 0x1190d), and the stones, trees, houses and forts. `picture_land` tells which of the maps in `LAND.RES`
  it is and what stands on it, with the turn of each thing, and how whole a fort is and whose. Voyages have no such map, and so no land.
  - `native/land.h` makes the ground from the map, which has 800 x 800 places of 32.4 m: heights every 8.1 m, with beaches, a sea floor, hills and
    mountains. The game itself goes on with its own map, so ships run aground where they always did. That takes 0.1 to 0.3 s, in the
    background. Most of it is `carve`, for each point of the land: so that has no branches or calls inside, and does four at a time.
  - It is there from the first picture on. Before a battle the ground is made (`expect`) while the sea waits for its paintings anyway, and then what stands on it is planted and drawn unseen (`waits`): so long
    the curtain is closed and the game stands still. The files are read as soon as the ships are ready, near every sea. Only where that takes longer than the curtain waits does the land come out of the haze.
    When another moment of the same battle is loaded, all plants around the new place come in one picture (`look`).
  - `new_land.gd` shows it in pieces, small ones near by and larger ones far away, whose edges move into each other without steps. The woods are
    planted in squares around the eye, by number, always the same ones. Stones, houses, forts and the trees that stand alone are where the
    original has them, and on the forts is the flag of their country. Below 100 a fort is a ruin. They are as large as the original's pictures of them:
    the models of forts at 0.68, houses at 1.4, barns at 1.2 (`FORT_SIZE`, `HOUSE_SIZES`).
  - Everything is seen from the same place and with the same horizon as the sea, and it is drawn a second time with only its distance: so
    ships behind land are hidden, and water that is not deep lets one see the ground (`shaders/sea.gdshader`).
  - The houses, forts and rocks (`art/land.py`) and the trees (`art/land_trees.py`) are made in Blender, their surfaces and the ground
    (`art/land_ground.py`) from textures and boulders of Poly Haven (CC0). Nothing in them is from the original; the shape of the land comes from the player's
    own `LAND.RES`.
- Rain (`new_rain.gd`) falls when the original has a storm: a veil under the deck and drops over it, but not over instruments and messages.
  The lanterns at the stern (`shaders/deck.gdshader`) burn from about 19:45 to 5:45, as long as they are whole in the painting.
- With "New graphics", all of this is drawn anew for every picture of the screen, so nothing is worked out that one does not see. Nothing here changes how it looks:
  - The sea is drawn in a view of its own (`_sea_view` in `new_sky.gd`) with all lines of the screen, but only half or a third of the pixels across (`SEA_ACROSS`), and laid
    over the sky (`shaders/sea_over.gdshader`). One looks along the water, so what is as high as a line is many pixels wide. Only the farthest rows (`SEA_ROWS`), where the edge
    of the waves against the sky is seen, are drawn with every pixel.
  - The sky works out the slow parts, its direction and colour without clouds, at the corners of a grid. The clouds, stars and noise are for each pixel.
    The shader puts the corners in their place itself, so whoever uses it needs the grid and `pixel_size`: in towns and rooms a pixel of its picture is larger than in battles.
  - What the deck hides: `game/data/deck/covers.png` says for each painting where it is solid (made from the paintings by `art/deck_covers.py`; run it again after a new painting). `NewDeck.below` are the shaders that
    ask it, by `hidden()` in `shaders/sky.gdshaderinc`. In the picture of the land the deck comes first and nearest (`shaders/land_deck.gdshader`), so all behind it is left out by the depth.
    Sky and sea are left out behind solid land as well, unless it is still coming out of the haze.
  - Pieces of the ground that lie wholly deep in the sea are not drawn (`Ground::highest`, `land_part(4)`). The picture of the distance only has the pieces up to the last ship or smoke (`NewShips.farthest`).
  - The small world of the ships is drawn only while a ship, smoke or a piece is in sight (`NewShips._switch`), and has shadows only with a ship.
  - The ground asks only for the textures that have a part in the pixel. The waves are read four heights at a time.
  - The land costs as much as it has triangles, not pixels. Fewer of them for a smaller picture was tried: far hills change their shape.
  - After a change to a shader, compare pictures of the same moment with the time stopped (`TIME` too), between two steps of the game as well.
- With "New graphics", the instruments (keys 1 to 4) and the messages are left out too (`Panel` in `native/wide.h`), bit 256 of `set_deck_art`. Four functions of the game
  draw them, 0x478b0, 0x482e0, 0x49300 and 0x49ff0. They do nothing else, but that the first asks to be taken away when there is no ship; that is kept. The hook is the
  second instruction of each, `mov ebp, esp`, so that nothing takes longer with "New graphics" off. `picture_panels` tells what is on them, from the same places in memory
  that the original reads: heading, wind, speed and the state of each gun; class, name, flag, sails (all, whole, set, wished), hull, shot, aim and distance;
  the water under the keel and the ground; the face and the words. A target that is no ship, fort or town is still drawn by the original.
  - `new_panels.gd` draws them at 72 % of the size, in the corners of the wide picture; the original has them at the edges of its middle 320 pixels. The numbers for the
    look are at its beginning. Lines, letters and numbers are drawn by the engine, everything else is in `game/data/panels`, made by `art/panels.py` and
    `art/panel_ships.py` in Blender. Each class of ship has its hull and masts, and each sail set and rolled up; so those that are lost are missing, in the original's order.
    The part of the hull that is lost is only a shade, from the bow to the mark on the scale below it.
  - The pictures are read in the background when there is a sea, and dropped 6 s after it is gone. Only when all are there is bit 256 set, so there is never a mixture.
  - The three faces are the original's own, from the player's `BATTLE.RES`, painted anew by `painter.gd` at the start.
- A duel begins while the world is still being drawn (0x71290), so everything that is changed for a picture has to be put back there too.
- Snapshots are taken between two worlds and without the changes, so they fit any width.

When the program is not the known version, nothing is changed and battles stay 4:3.

## Price notebook

`notes.h` puts `int 0xfc` at a few places of the original's code and does its work there, with the original's own functions for text and
pictures (`Machine::invoke` runs one of them at once).

- Notes are taken where a shop compares its prices with the highest and lowest so far. They are one text variable of the scripts,
  `port_price_notes`: 20 towns x 31 goods x 7 characters (price to buy, price to sell, day; digits to the base of 90 from `#` on). So the
  original writes them into its saves, an older save has the older notes, and a new game starts without any.
- "All prices" is one more row in the list of towns of "Trade Info". The row exists always and is hidden when the notebook is off or
  empty. Its page is the page of a town with other contents.
- Switched off, no notes are taken; the ones already there stay.
- Snapshots are taken without the changes, as with wide battles. When the program is not the known version, nothing is changed.

## Crew and Pay

`crew.h` puts `int 0xf9` at three places. Before a list is shown (`0x34c90`) it adds a row to the captain's list if there is none, so a
game that was going on before has it too. The row has a type whose function does nothing in the original, and opens the page that lists
the towns of one good, with other contents. The rows are not part of the original's saves. The page changes nothing.

What it says follows the original's daily update (`0x397c0`); in eight tested cases leadership then went the way the page said:

- The men eat 0.003 of a unit of food each a day. With food for two days or more leadership rises by 2-6, 2-4 or 1-3, by level of
  difficulty. With less it falls by 4%, with none by 13%.
- Pay is added up daily and becomes a debt monthly. While it is owed, `0x14d2ca` counts the days at sea. From the third day on leadership
  falls by 1-6% a day, more the longer it takes and the more is owed per man. Paying gives some of it back.
- In port none of this happens and leadership stays as it is. The code works out one more, but then stores the old number.

## Days left for the Indian treasure

The dialogue `to_026` sets `Date9`, the day the governor of Tortuga told you of the treasure. He waits 15 days (`_mi_9_2`).

- `deadline.h` puts `int 0xf8` where the sea map adds the text of a mark to its label (`0x60f40`) and gives it another text for the flag of
  the treasure. The mark itself, which is in the saved games, stays as it is.
- The reminder is added to the script that runs each hour (`_timer`), and uses the scene in which the boatswain calls you back in the first
  part of the story (`ep1`, dialogue `sh_112`). It comes once, at sea, with three days or less left, while `_mi_9_2` waits in the
  governor's room and the ship is not bound for Tortuga. `PortRemindDay` keeps that it was said.
- `PortRemindNow` marks that this visit is ours. The scene then leaves out the repetition that belongs to the story's own order. The next
  hour at sea clears it.

## Repainted pictures

`game/src/repaint.gd` and `game/shaders/repaint.glsl` run the network realesr-animevideov3 of
[Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) (BSD licence) as compute shaders. `tools/repaint_weights.py` makes
`game/data/repaint.bin` from the published file. Compared with PyTorch the result differs by at most 2 of 255 levels in full precision and
3 in half precision, which is used on Metal only: Godot cannot say which other cards have it.

- The library says which parts of a picture changed; only these and 18 pixels around them are redrawn. The result is the same as
  redrawing everything.
- On an M1 Pro: 35 ms for a wide battle, 120 ms for a full scene, about 15 ms when only the pointer moves.
- `Repaint.measure()` times it once. What would take longer than 45 ms waits until the picture is calm, and shows "Enhanced" until then.
- It needs Godot's "Mobile" renderer. Where that does not work, Godot falls back to OpenGL and the choice is disabled.
- Tested on macOS only so far.
- `game/src/painter.gd` paints still pictures with the same shaders and a second file of weights, see "The people" below.

## New graphics

So far these are the menu icons (`art/`, and `game/data/icons.png` with all of them), the text, the pages of the menus, the people of towns and rooms, the sword fights, and in battles and on voyages the ships and boats, their guns' smoke, shots and fires, the land, the sky, the sea, the instruments and the messages (see above), and the mouse pointers everywhere. The game itself is not changed:

- `native/icons.h` looks for the original's icons in the finished picture, as colour numbers, where they are always exactly the same. It
  puts back what is behind them, which it knows from the player's own `GBKG.RES`, and reports where they were.
- `game/src/new_icons.gd` draws the new ones there. Whatever covers an icon, such as the pointer, stays in front.
- The buttons for exit, shop, shipyard and main menu have the same pictures and are replaced too, and so are the arrows and the button
  to the sea (`art/buttons.py`, `art/sea.py`).
- The ten icons with people are made on the player's computer, see below. Until they are there the original's stay.
- An icon that something large covers, or in front of an unknown background, stays as it is.
- The search takes about 1 ms for each picture of 640x480 and none for other sizes.
- `native/texts.h` reads the text in the same way: each letter is an exact copy of one in the fonts of the player's own `BATTLE.RES`, in
  one colour. It finds out the colours of the letters and their shade by itself, so it needs no list of screens. Behind the text it puts the
  background of the menu, or, in conversations, colours from right next to the letters. `game/src/new_text.gd` writes it in Josefin Slab.
- Both work on the picture without the pointer: the game keeps the pointer's shape (0x16f324), its place (0x16f31c) and what it covers
  (0x16fb28), so `Machine::lift` can take it off and put it on top again. Nothing is hidden, and moving it needs no new search.
- Text is only read again around the pixels that changed: up to 13 ms for a new screen, usually about 1 ms.
- The mouse pointer is taken out of the picture for good (`native/pointers.h`). The kept shape is compared with the 31 `.cur` files of the player's `BATTLE.RES`, so the
  library knows its number, and how dark its colours are in a fade. `game/src/new_pointers.gd` draws the new one (`art/pointers.py`) at the same pixels, over everything else.
  The hand is a picture of a model made with Tripo, seen from above like the original's; its finger tip is where that one's is.
  A shape that is not known stays as it is. The places that count for a click are the game's own and have not changed.
- Text that can be clicked shows that the pointer is over it. `native/hover.h` reads from the game's own windows, lists and columns in memory what a click there would hit, and hands on its place
  with the picture (`picture_target`): a row or the head of a menu page, a button with words, a row of a list, an answer in a conversation. The ends of the answers are only on the stack of 0x5a3a0. It says nothing
  for what is chosen already, cannot be used or lies under another window, while another button is held, and in a fade.
  `game/src/new_hover.gd` says how much each text is lit: it turns into light gold within 0.08 s. What is chosen is white. The original only marks an answer, white instead of nearly white, which
  cannot be seen in the thin new letters. The book at the start and the orders on the map of a battle have the original's own marks. Things, people and exits have none: there the pointer itself
  changes. It takes less than 0.02 ms for each picture, and 1 ms more while a text gets lighter.
- Everything needed is prepared in the background, on the start screen already if the setting is on. With the setting off none of this runs.
- The words of the book at the start (New Game, Load Game, Quit, also in German and French) are pictures. They are found at their fixed
  places and drawn in Quintessential (`game/src/new_words.gd`), below everything else, so that a dialog covers them.
- Not replaced: words that are part of other pictures.

### Never the original first

Where there is something new, the original's is not to be seen before it, not for one frame. New pictures have to be read (a file) or painted (once on each computer), and a picture of the library
is made before anybody can know what is on it. So:

- `game/src/curtain.gd` lies in front of the picture, behind the messages and the menu. After everything has been prepared for a frame, but before it is drawn, it asks `_waits` in `game.gd` what of the
  original would be seen now. If there is something, it shows what was in the window last until that has come; the game goes on behind it. Each of the new layers says so itself (`waits()`): something of its
  own is on the screen, is not there yet and will come. What will never come (no new picture, a card that cannot paint) is not waited for.
- After a change of the screen the library may not know for some pictures what it is. For up to 0.3 s that is waited for too ("unknown"), 1.5 s after a game was loaded, at sea up to 4 s, because before a battle or voyage the original
  only shows a pattern. A dark picture hides nothing and is never waited for.
- A layer that tells the library of something new (a person, a page, the instruments) calls `Curtain.ask()`: only the library's *next* picture is without the original's, so one is made at once (`look_again`)
  and the curtain stays until it is there.
- As long as it is closed the painter may take 30 ms of each frame, everything that is ready is shown without blending, and it opens after 4 s in any case (10 s for a sword fight, which has a hundred
  paintings). Then the original's stays where something is missing, and the new one comes softly.
- When the port's own menu has just gone (after a quick load, or when "New graphics" was switched on) the last picture of the window still has it. So the one before the menu is kept (`Curtain.before_menu`).
- What was painted is kept (`game/src/kept.gd`): places, people, towns in their frames, the pale pictures of the menus, the ships of the map, the fencers and the icons with people, all in the player's folder,
  about 65 MB. The name of a file has a version, and a hash of what it was made from. What is not there yet is painted ahead in quiet moments, with 40% of a frame's time: first what is near the place
  one is in, then the men of the sword fights, then everything else. After 6 or 7 minutes in towns (M1 Pro) nothing is left. At sea, in
  fights and during films nothing is painted ahead (`Painter.resting`), but for the two of the fight that is on.
- Usual waits: 50 to 150 ms for a place, a page or a film whose pictures are kept, 1.3 s for a place that nobody has painted yet, up to 1.2 s for the first battle or voyage (2 s at a coast), 0.6 to 0.9 s for a later battle at another coast.
- The game draws on the screen itself, line by line. A 640x480 picture that is not that of the look before, 8 ms ago, may be from the middle of that. It is only taken when it is the same twice, or after 6 looks
  (`Machine::drawing`, only in the port, not in the headless player). A menu page with squares that are nothing known is left out for up to 8 looks (`Pages::unfinished`), as papers are.
- To test it: let everything that is the original's have one colour (give `show_picture` other pixels) and look at every frame that is drawn.

### The map of a battle

The map of F8 (0x690b0 opens it, 0x65170 draws it, 0x673f0 has its keys and mouse) is drawn anew on the whole window: `game/src/new_battle_map.gd`.

- The original goes on drawing its own underneath. So saved games, fades and turning the setting off need nothing, and whatever the port does not know, such as a
  dialog over the map, is seen as the original draws it: then the new map is not shown at all.
- `native/battle_map.h` sees by the frame round the map (`border`) and by whose turn it is to get keys (0x1bc56a, 0x1bc56e) that the map is open. `picture_battle_map`
  tells what is on it: its centre (0x153270) and scale (0xce2d8, units of the world for each pixel), the 45 bytes the game has there for each ship, fort, boat and house
  (0x15326c), the wind, the limits of the battle, the chosen ship, the square being drawn, the scrolls with text, the states of the buttons and the pointer.
- A place of the world is at 239 + (x - centre) / scale of the original's picture, and 2048 units are one place of `LAND.RES`.
- On a wide window the map has more of the world on both sides, and the panel stands further to the right. `BattleMap::mouse` moves the mouse to where the original has
  the same thing. For what only the new map shows the original has no place: there the functions that look for what is under the pointer, draw the square and
  blink the chosen ship ask with `int 0xf1` how far away it really is. The menu of
  orders is opened where all of its lines fit and shown beside the ship; as long as it is open, the mouse is kept away from where the original has it. Without a
  wide window the program is not changed at all.
- The colours of the ground are the original's for each height (`shaders/battle_map.gdshader`), and so are the hills and the coast: they come from its own 800x800
  heights (`Ground::map`), not from the finer ones of `land.h`, whose ridges and sandbanks belong to the view from the deck. The original's map has each height at the
  upper left corner of its place. The sea ends at a height of 39. On the small map it has the original's four blues, which change at 10, 21 and 31. On the large map
  the original lays the same picture of the sea under everything, light at the upper left and dark at the lower right; `open_sea` in the shader has its colours, over
  the whole width of the window. The hills are smoothed more than the coast and the depths, where islands and ponds of a single place have to stay as large as they are. Colours,
  sizes and places are constants in `new_battle_map.gd`, measured in the original's pictures.
- The map moves smoothly to a new place or scale. The game's own steps are the same.
- The ships are the original's three, without guns, with some and with many (`ship1-00.spr`, `ship2-00.spr`, `ship3-00.spr` in `MENUMAP.RES`; 0x63620 says which kind
  of ship has which). They are read from the player's files, painted once more by `painter.gd` and turned; the original has a picture for each of the 16 directions,
  with the same drawing. What one can click on are its pictures too (0x64950), so it is what one sees.
- Forts, houses and rowing boats are our own models from above, rendered once with their surface and the direction it looks in (`art/battle_map_things.py`), so that
  the light comes from the upper left however they turn. `art/battle_map_frame.py` makes the golden chain, `art/battle_map.py` wood, scroll, flags and the
  grain, and puts everything together in `game/data/map`.

### Cartoons, the book of the introduction, credits

The original plays them as always, with its clock, sound and keys. `Machine::film()` says which picture of which film it shows (flag 0x1bc858,
number 0x1bc864, name at 0x1bc64c) or how far the credits have rolled (0x12956c, 0x129574). `game/src/new_films.gd` draws over it what belongs there.

- `native/films.h` reads the same film from the player's files once more, in a thread, up to 24 pictures ahead. It takes out the dots of the 256
  colours, says what differs from the picture before, when each picture is due, and gives the subtitles. Numbers of pictures are the game's, from 1.
- The network of `repaint.gd` then redraws what changed, a few layers for each picture of the screen and at most half of its time. What is not
  ready when it is due is shown without the network. If four pictures of a film came too late, only those that stay longer are redrawn.
  On an M1 Pro a whole picture (320x400) takes 54 ms of the graphics card; most cartoons change 1 to 24% of it. They run at the full 120 pictures a second.
- The drawings stay as they are, and so does the time each is shown. Only where the camera moves and nothing goes in front of it there are pictures
  in between: along the forest in TEMPLE and DWARF after the leaf is gone, and the zoom at the end of UNCLE (`MOVES`, `film_move.gdshader`). How each
  place moves was worked out by `art/film_moves.py`; the other move of UNCLE is left out, because two people walk in front of it.
- The book (START, and the end of DEATH, TRUM, TURMA and DWARF) is our own: `new_book.gd` has the pages and when they are turned, all by the numbers
  of the pictures of the film. `book_model.gd` is the closed and opening book in three dimensions, `book_page.gd` two open pages, `book_map.gd` the
  maps with flags, ships and smoke. Pages 2 and 7 show a small sea of our own ships, sky, sea, smoke and land (`book_sea.gd`), first as an engraving. The
  pictures with people are the player's own, made sharp. Paper, covers, ornaments and maps are made by `art/book.py` and `art/book_maps.py`.
- The words of the book and the credits are nowhere in this repository. In the films they are painted, but each letter always has the same shape. `films.h` reads
  them from the player's own files when the film begins: from a page that is empty and the same page when it is full, with `game/data/book/letters.bin`, a
  table from hashes of shapes to letters (`tools/film_letters.py`). It also finds in which picture each letter appears. All 335 lines of the 21 films with a book are
  read right. They are written in Felipa.
- The credits are six pictures in BOXES.RES. `new_credits.gd` reads them in the same way and rolls the lines smoothly.
- Wrong German and French words are corrected by the short rules in `game/src/spelling.gd`.
- Subtitles (`subtitles.gd`): the words the original shows on a computer without digital sound. They need no "New graphics".
- Everything is made for the size of the window. Files are loaded in threads, and what the small sea needs is drawn little by little during the first page, so that
  no picture of the screen comes late.

### The people

Figures, portraits and the glass behind the words. The game draws them as always, and `native/people.h` takes them out of the finished picture:
if the game did not draw them, they would be missing in snapshots, which others may load with the original's graphics.

- The game's memory says who is there: the list of people at 0x14ede8 (82 bytes each, their order at 0x14edf0, how many are drawn at 0x14ee18), and
  what it keeps of the picture behind each of them, 0x14e810 for the figures and 0x14e918 for portraits and glass (its colours: 0x14e710). The
  names of the pictures come from the list of resources (0x16f10c). From these the library knows each dot that belongs to a person, and what is behind.
- Dots that are not as the person's picture says belong to something in front: furniture, the pointer, a dialog, another person. They stay, and
  Godot leaves them out of the new picture. Text is taken out before.
- `picture_people` tells of each layer: name in `PERSON.RES`, place, and how much darker or redder the palette of the hour makes it. It also
  gives the names of all who are in the room, so that their portraits can be made before they speak.
- `add_person` gives the library the original's picture, and `person_ready` says that there is a new one. Until then the original's stays.
- `game/src/new_people.gd` reads the pictures from the player's own `PERSON.RES` and has them painted, once, in the colours of the day. A portrait's
  head is cut out of its flat backdrop, which is then drawn as one colour, and gets the new frame. The paintings are kept in `user://people` (15 MB for all). The hero always has the face of scene 45,
  because in half of the other palettes it is brown and dull (`HERO_ALWAYS_BRIGHT`).
- `game/data/people/<name>.webp` would be used instead of painting that picture. There are none so far.
- `game/src/painter.gd` does the painting: a network that takes the dots of the 256 colours away, then the one of "Repainted" at half the size, and
  half of each. The first is that one trained further on paintings (`art/people_network.py`). It works a little in each frame, at most
  a quarter of its time, 40% for what is needed later, and 30 ms while the curtain is closed for it. On an M1 Pro a portrait takes the card 70 ms and is there after 0.2 s; four figures and five portraits take 1.6 s, the figures first.
- Where the card cannot do it, the original's people stay.

### The sword fight

The original draws the whole picture of a fight in one function (0x6fff0), once in each step of 1/10 s. With "New graphics" `native/duel.h` leaves that
out, but only once Godot has said that all of the new picture is there (`duel_ready`, again for every fight), and tells the numbers instead (`picture_duel`): the place, the hour and the
weather, the camera, the picture, step, strength and stamina of both, and the men of both sides. The fight itself, its clock and its keys are not touched.
The first step of a fight is still drawn by the original. It is not shown (`holds` in `new_duel.gd`): the picture before the fight stays and the game stands still until all is read,
about 0.3 s, and until the pictures of both men are painted, 8 s at most, if there was no time for that before. A snapshot has the original's picture too; after it is loaded nothing is shown until the next step (`Duel::waits`).

- What the original draws over it later, a dialog or the pointer, is found as what has changed in the left out picture, and shown in front (`duel_front.gdshader`).
- Before a snapshot or when the setting is turned off, the original's picture is drawn after all, so both are always whole.
- `game/src/new_duel.gd` shows it, as wide as the window with "Wide sea battles". Sky and sea are those of the battles, the deck is our own ship's. Town, jungle and
  the three walls in front of them are made by `art/duel_places.py`, the panel by `art/duel_panel.py`. All are laid out as the original's.
- The camera and the two glide from one step to the next. The next step is known if nothing happens (98 of 100 times), so what is seen is half a step behind the game,
  50 ms, and never more. The game itself hears the keys as fast as before.
- `game/src/duel_men.gd` has the 85 pictures of the hero and the 297 of the four opponents painted from the player's own `HERO.RES` and `ENEMY.RES`, as the people of the towns,
  in the background, those of the running fight first. `native/fencers.h` then takes out the blade, also where it is in front of the man, and works out the round forms. They stay in the player's folder,
  `fencers/<version>`; raise `VERSION` when anything about them changes. A move is shown with the new pictures as soon as all of its own are there, until then with the
  original's, sharp.
- `game/src/duel_man.gd` shows one of the two in the light of the hour, with a new blade. Between two pictures the nearer one is bent along 15 joints
  (`duel_man.gdshader`). The joints are numbers in `game/data/duel/men.json`, set by `art/duel_joints.py`; "hard" there names the steps where bending would
  show, which change at once as in the original, and "blades" the blades that the library does not find by itself.
- Where the card cannot paint, the whole fight stays the original's.

### The treasure maps

`game/data/papers/treasure_01.webp` to `treasure_18.webp`, 2880x2160, take the place of `trmap01` to `trmap18` in `GBKG.RES`. 15 and 17 have no
files, because the original's are the same picture as 1.

- `art/treasure_maps.py` makes them, in 4 to 18 seconds each. Each map is a function with all its numbers. Places are pixels of the original's screen
  of 640x480, because a player finds the treasure by what stands where: arrows, numbers and letters must keep their places.
- `art/papers_pen.py` is the pen: strokes along a few points, with a pressure that changes. `art/papers_sheets.py` makes the five papers and the wood
  below them. The board is made 3840 wide and cut, so that it can go on at both sides of a wide screen.
- What could not be recognised for certain in the original is drawn in the same shape and not explained into something else.

### The pages of the menus

The wooden page with its chain, the boxes ("Are you sure?", sound, saving, lists), their buttons and scroll bars, the page of a town and the waiting
page before a battle.

- `native/pages.h` lays a page together from the original's own parts, as the game does it: board, rim of the chosen half, borders, bars, the picture of
  each half, and boxes at any place. What is not equal to that lies in front of it. It then looks for the parts that are drawn anew: buttons with words,
  arrows, small flags, the table of relations and its scale, the pictures of the twenty towns, sunk fields and scroll bars, and the star that runs over
  the chain. `picture_page` tells all of it, how dark the page is while it fades, and which pixels still have to be the original's (the icons with
  people, the pointer).
- `set_pages` gives the library these parts, from the player's own `GBKG.RES`, `BOXES.RES` and `BATTLE.RES`. Without them nothing is looked for. A page
  with something unknown behind it, or in other colours, is not found and stays the original's as a whole.
- The search takes 2 to 3 ms for a new picture of a page, 4 to 8 ms with a box on it, 0.3 ms for one without a page, and nothing while the picture stays
  the same. It runs in the thread of the game, not in that of the window.
- Icons and text that a box covers partly are known from the picture before it was opened. The letters in the boxes of light wood touch each other;
  `Texts::tight` reads them.
- `game/src/new_pages.gd` draws the page. The board is one picture of 3840x2160 (half of that for windows up to 1200 pixels high), with 480 pixels of wood left and
  right of the page; in wider windows it goes on mirrored. Rim, pale pictures and shadow are put on by `menu_page.gdshader`, boxes and
  buttons are shaped and lit by `menu_wood.gdshader`, from the wood of the board. `menu_rest.gdshader` shows what is left of the original.
- The words of the buttons are text in the game's language. In the original they are pictures and English in all three; here they are translated.
- The pale pictures behind the lists: ships, shop, shipyard and armourer are our own. The people and the wave are still the original's, taken out of
  the wood and painted by `painter.gd`.
- `game/src/new_frames.gd` draws the framed pictures of ships and towns: `NewFrames.draw(self, place, "galleon")` or `"city03"`, inside of `_draw()`. The
  pictures of the towns are the painted places of the player's own `SCENE.RES`, painted anew and made small, under our own sky.
- The pictures are made by `art/menu_wood.py` from renders of `menu_page.py`, `menu_pale.py` and `ship_pictures.py`. Colours and sizes of the look are at the head
  of `menu_wood.py`, `menu_page.gdshader` and `new_pages.gd`.

### The icons with people

Ten icons and three buttons show people: hero, boatswain, captain, sailor, gunner, fighter, person, crew, prisoner and the team of the credits. The people are the
player's own, from thirteen pictures of `PERSON.RES`; only numbers and our own things are shipped.

- `game/src/icon_people.gd` reads the pictures as `new_people.gd` does and has them painted by `painter.gd`, after everybody who can be seen. Where the card cannot do it, they
  are only made larger, and the icons are a little rougher.
- `game/src/icon_kit.gd` puts the icons together in a thread. A recipe says which picture, which outline of it, which areas get which colour (light and shade stay), and where it
  stands. Then come the shadow and the edge of the other icons. The hero stands before blue, as in the original.
- Cannon, sword, sail, spyglass, bars and computer are models of `art/icon_things.py`, in `game/data/icons`.
- The result is kept in the player's folder, `icons_with_people.bin` (0.8 MB), with a checksum. It is made again when the file is damaged, when the player's files are others, when `VERSION` in `icon_people.gd` goes up (do that
  after every change of recipes, things or painter), or when there was no network and now there is one.
- If there is a `game/data/people/hero45.webp` or `per50101.webp`, the icon of the hero or the boatswain shows that portrait.
- As the library has to find them in any case, they are in its list from the beginning, with the number for "stays as it is"; `NewIcons.show_people` puts in their own.
- On an M1 Pro they are there about 6 s after the game began the first time: up to 0.5 s for reading, 4 to 5 s for painting a little in each frame, 1.2 s for putting them
  together. From then on it takes 7 ms, on the start screen.

### The towns and rooms

The 74 still pictures of `SCENE.RES` that the game uses. The player's own painting is made sharp and four times as large while the game runs, with the same painter as the
people, and drawn under them with the sky of the port, the light of the hour, a little haze on far hills, and at night lit windows and candles.

- `native/places.h` says which place is seen. The game draws it as always and nothing is changed. The number the game keeps at 0x14ed20 (0x56a80 draws it)
  is where it is going; the old place stays in the picture for about a second after that. So the library compares the picture with those of the last twelve places
  (`add_place`), in squares of 16x16 pixels, and needs 20 squares that fit. A page of a shop over it, a menu or the sea are no place.
- Every pixel that is not as the place has it lies in front: signs with names, the pointer, people without a new picture. It stays as it is. Text and people with new pictures are taken out before. Behind letters is what is around them.
  The original's sky is a picture with the colours from 224, black, or in some rooms one colour for the hour, which is the one found most in the windows. A sign that covers such a window is not taken for it, because its colour is beside the window too.
- The scripts lay two things there (`describe_ST_thing`, pictures in `THINGS.RES`): the flag on the deck (scene 50), one of five, and the bottle at the shipyard (scene 22).
  The library gets them with the place and says which one it sees. They are painted with a little of the place around them and stand in its light.
- `picture_place` tells of the place the game goes to and the one that is seen, its hour and weather (the scripts' `time_day` and `weather`), how far the picture has
  faded (two colours that never get the tint of the hour tell it), the weather to come, the thing that lies there, and what is in front. Comparing takes 2 ms on the library's thread when the picture changes.
- `game/data/places/places.json` holds what was worked out by hand for each place, in pixels of the original's 640x480. Shapes are lists x, y, x, y ...
  - `sky`: `out`, a `window` or door of a room, or `none`. `to`: the heading one looks to. `horizon`: its row. `focal`: 560 if not given; more makes the clouds larger.
  - `hills`: far away, each with how much haze first; `hills_like`: only these colours of them (red, green, blue, how much another may differ).
  - `windows`: with a lamp behind them. The first number says up to how bright the panes are painted, below 0 from how bright on; the rest stays dark, as bars do.
  - `candles` that stand together: middle and reach of their light, how high the flames are, and where the wicks are. `panes`: windows of a room that the day shines through.
  - `dark`: how much of the night gets there. 1 outdoors and with candles, 0.62 in other rooms. `things`: see above.
- `game/src/new_places.gd` reads the place from the player's own `SCENE.RES` in a thread and could show it at once in the new light. The painter makes it four times as large
  when the people are done; it begins as soon as the game is on its way to the place, or long before in a quiet moment. It is kept as a WebP of about 0.6 MB in `user://places` (all 74: about 45 MB), named after its version, number and content.
  Three paintings stay in memory, 26 MB each.
- The scroll with the hour and the name of a way out is the one of the map of the sea, and so is the new one. The game remembers where it has drawn the last one (0xce238), the picture says whether it is still
  there (`Papers::sign`). It is as bright as its colour in the palette.
- `game/shaders/place_light.gdshaderinc` is the light, for the place and for the figures: outdoors the colours of `new_sky.gd`, warm on what is bright and that of the sky on
  what is dark; closed rooms get only a little darker at night, less without candles. Portraits keep the light of the original,
  but not all of its deep blue from three to six in the morning (`NewPeople.calm`).
- Without a painter the original's painting stays, in the same light. The water of harbours is part of the painting and stands still.

### Papers and maps

The letter, the ship's log, the book at the start, the treasure maps, the two maps of the sea (with and without names) and the chart of a voyage.

- `native/papers.h` compares the colour numbers of the picture, without the pointer, with the pages of the player's own files, which `new_papers.gd` reads. The numbers stay
  the same while a picture fades, so the new page is there from the first moment; it is made as dark as the palette makes the original's (`tint`).
- The map of the sea is then put together as the game would do it, from the places in its memory (towns 0x151318, 386 bytes each; own marks 0x150160, 137 bytes each, their number at
  0x151280; the ship 0xcd6a0; what is put away behind scrolls and the framed picture 0x151284, up to 0x151304). A mark is told only if the screen shows it. Every pixel that this does not explain is
  "in front" and stays as the original drew it, such as the pointer. So nothing can be missing: at worst it is not sharp. A dialog that lies on a page may have some colour numbers
  of that page; such small holes in what is in front are closed.
- The words on the scrolls and the text one types are written by `new_text.gd` as everywhere, there in one dark blue without shade; they are taken out before.
- `picture_paper` gives the name of the page, the tint, the marks and the mask of what is in front. It costs about 0.3 ms for each picture that changes, up to 1 ms when the page is new.
- The chart of a voyage is drawn over the world of a battle. `int 0xf0` at four places (0x5e45a, 0x5e480, 0x5e4fa, 0x5e528) keeps the world without the chart, the way in pixels
  and the date, so our land lies over the new sky, sea and ship. The way is that of the original, drawn as a line. The original's chart is only left out when ours is read
  (`set_voyages`). The date stands in the lower right corner of the window, however wide that is.
- `game/src/new_papers.gd` draws it all. The pictures are in `game/data/papers`, at 4.5 pixels for one of the original's 640x480, 16:9; `<name>_sides` has the rest up to 2.4:1 and is only read for
  such a window. A page is shown when all its files are there; until then the curtain is closed. They are read in threads,
  the letter, the log and the chart already when the icon, the map or the deck that leads to them is on the screen, and let go 30 seconds after they were last needed.
- `art/papers.py` makes the papers; `art/papers_sea.gd` and `art/papers_ship.py` make the sea and the ship for the book at the start.
- `art/sea_map.py` makes the maps: the coasts of Natural Earth and heights of ETOPO, bent by a table of numbers so that every coast is where the marks of the original
  expect it, and the marks. It prints where the lines of the degrees meet the frame, for `WEST` and `NORTH`: frame and numbers are drawn by Godot, because they go with the window.
- The framed picture beside a town or one's own ship comes from `new_frames.gd`. Its number is that of `city00` to `city19`, or 100 and the kind of ship, from 1 in the order of `NewFrames.SHIPS`. Until it
  is read the curtain is closed.
- `treasure_01.webp` to `_18.webp` are for trmap01 to 18 (15 and 17 are the same as 1). Where there is none, the original's map stays.

## Building

- `native/build.sh` makes the library for Godot on the current system. Windows needs MinGW.
- Then open `game/` in Godot 4.8, or run `godot --path game`. On a fresh checkout Godot 4.8 crashes on exit after the first
  `--import`, because it discovers the library during that run. The import itself is complete. To avoid it, first write
  `res://sealegends.gdextension` to `game/.godot/extension_list.cfg`.
- Export presets for macOS, Windows and Linux are in `game/export_presets.cfg`. GitHub Actions builds all three.
- `native/build_headless.sh` makes `work/headless`. The steps are listed at the top of `headless.cpp`.

## Versions and updates

- The version is `config/version` in `game/project.godot`. The start screen shows it in the lower left corner, and the macOS app gets it as its own.
- When the start screen opens, `game/src/updater.gd` asks GitHub for the latest release, unless the player turned that off ("Look for a new version" in
  the settings). It sends nothing but the request. Without an answer nothing is said; a private repository gives none.
- A newer version shows beside the version. It opens a page (`game/src/update_page.gd`) with the text of the release and "Update and restart",
  "Skip this version" and "Later". Where the update cannot be put in (a folder that cannot be written to, a release without a file for the
  system), it offers the download page instead.
- An update is only put in if its SHA-256 is the one GitHub keeps. The old files wait in `.sealegends-update` beside the program until the new
  version starts; if a file cannot be moved, all go back.
- To make a release: set `config/version`, commit, tag that commit `v<version>` with a message that tells players what is new, and push the tag. GitHub Actions
  builds the three files and makes a draft of the release. Players see it once it is published there. The names of the files must stay as
  they are in `build.yml`: the updater looks for them.
- To see the page without a release, start from the source with `-- --fake-update=0.9.0`. To try a whole update, export two versions, serve the newer one
  and a `latest.json` like GitHub's from your own computer, and start the older with `-- --update-test=<address of latest.json>`.

## Tests

- `tools/cpu_check.py`: the interpreter against Unicorn, one random instruction at a time (usage at the top of the file).
- `native/cpu_test.cpp`: with a number, so many random programs, once by `Cpu::step()` and once by `blocks.h`: `work/cpu_test 20000`.
- `game/tests/library.gd`: the library loads; needs no original files.
- `game/tests/updater.gd`: versions, releases and the exchange of the files; needs no original files and no network.
- `game/tests/features.gd`: everything the port adds.
- `game/tests/pictures.gd`: every shader, the painter, and battles at sea with made-up numbers, drawn without the original game. For trying another system or graphics card; before a
  release GitHub Actions runs it on Windows (Direct3D 12) and Linux (Vulkan), and opens the app there. Also by hand: `gh workflow run build.yml`.
- The other files in `game/tests/`: loaders and the script interpreter against the original files, and a run of the game in Godot.
- `tools/anr.py`, `tools/land.py`, `tools/save.py`: check whole files.
- `tools/dosbox_capture.sh` and `tools/compare_picture.py`: compare the port with the original in DOSBox-X.
