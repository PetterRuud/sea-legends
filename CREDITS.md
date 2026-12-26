# Credits

## The original game

Sea Legends was made by Mir Dialogue and published by Ocean in 1996. Everything that makes it the game it is comes from them: the rules, the story, the
towns, the people, the music and the voices. None of it is in this repository or in the downloads; the port reads it from the player's own copy. The names of
everybody who made it are in the credits of the game, which the port shows too.

## The port

[PetterRuud](https://github.com/PetterRuud) started the port and leads it: what it should do, what stays as in the original, how everything new looks, and
playing it to find what is wrong.

[Claude](https://claude.com/claude-code), an AI by Anthropic, did most of the work at the keyboard under that lead:

- the code: the interpreter that runs the original's program, the DOS PC around it, the start window, the new graphics, and the corrections
- finding out how the original works, and where its mistakes are
- the scripts in `art/`, which make the icons, maps, books, coasts, sea, sky, masts and sails
- the tests, the builds, and the documents

[Tripo](https://www.tripo3d.ai), also an AI, made these for the port:

- the painting of the start window and the web page
- the pictures of the decks and their cannons
- the hulls of the ships, from drawings of our own
- the hand of the pointer

## Software

| | | Licence |
|---|---|---|
| [Godot Engine](https://godotengine.org) | runs everything | MIT |
| [ymfm](https://github.com/aaronsgiles/ymfm) by Aaron Giles | the sound chip of the music | BSD 3-Clause |
| [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) by Xintao Wang | the networks that repaint the original's pictures | BSD 3-Clause |

The network for people was trained further for the port with 182 paintings of the [Cleveland Museum of Art](https://www.clevelandart.org/open-access) (CC0),
listed in [art/people_paintings.txt](art/people_paintings.txt).

## Fonts

All under the SIL Open Font License 1.1.

| | |
|---|---|
| Josefin Slab, by Santiago Orozco and the Josefin Slab Project Authors | menus and texts |
| Felipa, by Fontstage | the book of the introduction, and the credits |
| Quintessential, by Astigmatic | the words in the book at the start of the game |
| IM FELL English, by Igino Marini | the names on the map |
| Lobster, by the Lobster Project Authors | the name of the game in the logo |

## Surfaces and maps

- [Poly Haven](https://polyhaven.com) (CC0): wood, walls, roofs, sand and rocks, and some plants and things in the pictures
- [ambientCG](https://ambientcg.com) (CC0): paper
- [Natural Earth](https://www.naturalearthdata.com) (public domain): the coasts on the maps
- [ETOPO 2022](https://doi.org/10.25921/fd45-gt74) of NOAA (public domain): the heights on the maps

Which picture uses what is in the `license.txt` beside the pictures and models, in the folders of [game/data](game/data).

Everything else is the port's own, under the GNU General Public License, version 3 ([LICENSE](LICENSE)).
