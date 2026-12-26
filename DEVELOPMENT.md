# Development

The player's own `SL.COD` runs in an x86 interpreter written in C++ (`native/`), which [Godot](https://godotengine.org) loads as a library. Around it is
just enough of a DOS PC. What the port adds or corrects is put on top while the game runs; the original's files are only read. How all of it works:
[docs/runtime.md](docs/runtime.md).

What is left to do is in the [issues](../../issues). The licence of the port is the GNU General Public License, version 3 ([LICENSE](LICENSE)); every
download has it as `SeaLegends-LICENSE.txt`.

## No files of the original

This repository must never hold anything of the original game: no files, no decompiled code, no sounds, and no pictures that show its
art, also not repainted. That goes for issues and documents too. These folders are for such things, and git leaves them out:

| Folder | |
|---|---|
| `original/` | your copy of the game |
| `work/` | everything made from it: decompiled code, recordings, saved states, tests |
| `export/` | built apps |

## What is where

| Folder | |
|---|---|
| `native/` | the interpreter, the DOS PC around it, corrections and additions. A list of the files is in [docs/runtime.md](docs/runtime.md) |
| `game/` | the Godot project: `src/` scripts, `shaders/`, `data/` our own pictures, models and fonts, `tests/` |
| `art/` | makes what is in `game/data/` |
| `tools/` | reads the original's files, and compares the port with it |
| `symbols/` | names of functions in the original |
| `docs/` | what is known, and how the port does things; `index.html` is the web page |

## What you need

- Godot 4.8, the standard build
- A C++17 compiler: Xcode's command line tools, g++, or MinGW on Windows
- [Your own copy of the game](README.md#get-the-original), unpacked into `original/`. Not for building, only for playing and for most tests
- For `tools/` and `art/`: Python with [uv](https://docs.astral.sh/uv/). Some also want Blender 5, Ghidra, DOSBox-X or ffmpeg

`godot` in the commands below is the program in `Godot.app/Contents/MacOS/Godot` on a Mac.

## Building

```sh
native/build.sh                                                               # the library, for the system this runs on
mkdir -p game/.godot
echo "res://sealegends.gdextension" > game/.godot/extension_list.cfg          # see below
godot --headless --path game --import
godot --path game                                                             # play
```

- The third line is only for a fresh checkout. Without it Godot 4.8 crashes on exit after the first `--import`, because it discovers the library during that
  run. The import itself is complete.
- You can also open `game/` in the editor of Godot.
- `native/build_headless.sh` makes `work/headless`, which runs the game without a window from a list of steps. The steps are listed at the top of
  `native/headless.cpp`.

For an app, install the export templates of Godot 4.8 and choose macOS, Windows or Linux, the presets in `game/export_presets.cfg`:

```sh
mkdir -p export/macos
godot --headless --path game --export-release macOS
```

[GitHub Actions](.github/workflows/build.yml) builds all three with every push to `main` that changes more than documents, `art/` or `tools/`. The apps are
kept for a week, as artifacts of the workflow run.

## Tests

These need no files of the original:

| | |
|---|---|
| `godot --headless --path game -s tests/library.gd` | the library loads |
| `godot --headless --path game -s tests/updater.gd` | versions, releases and the exchange of the files; needs no network |
| `godot --headless --path game -s tests/recomp_launcher.gd` | `recomplauncher.json` fits the port, and a wrong copy is refused |
| `godot --path game -s tests/pictures.gd -- <folder for pictures>` | every shader, the painter, and battles at sea with made-up numbers. For trying another system or graphics card |

GitHub Actions runs the first three with every build. Before a release it also runs `pictures.gd` on Windows (Direct3D 12) and Linux (Vulkan), and opens the app
there. Also by hand: `gh workflow run build.yml`.

With the original:

- `game/tests/features.gd`: everything the port adds. It changes settings, so give it an empty home folder. How to start it is at the top of the file.
- The other files in `game/tests/`: loaders and the script interpreter against the original files, and a run of the game in Godot.
- `tools/cpu_check.py`: the interpreter against Unicorn, one random instruction at a time (usage at the top of the file).
- `native/cpu_test.cpp`: with a number, so many random programs, once by `Cpu::step()` and once by `blocks.h`: `work/cpu_test 20000`.
- `tools/anr.py`, `tools/land.py`, `tools/save.py`: check whole files.
- `tools/dosbox_capture.sh` and `tools/compare_picture.py`: compare the port with the original in DOSBox-X.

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
  builds and tests the three files and publishes the release at once, without a draft in between: from then on the game offers it to players. The names
  of the files must stay as they are in `build.yml`: the updater looks for them.
- GitHub does not let a pushed `v` tag be moved or deleted, nor the files of a published release be changed; its text can be. If a test fails, nothing
  is published; correct it and make the next version. A trial build before the tag (Actions, Build, Run workflow) runs the same tests and is not needed.
- For a release the Mac app is signed and Apple checks it (`tools/sign_macos.sh`, the job `sign` in `build.yml`), so that it opens like any other app. To try
  it without a release: `gh workflow run build.yml`; the result is in the file `release` of that run. It needs these secrets of the repository
  (Settings, Secrets and variables, Actions). Without them the job only warns, and macOS asks the player to allow the app.

  | Secret | |
  |---|---|
  | `MACOS_CERTIFICATE` | the Developer ID Application certificate with its private key, saved from Keychain Access as `.p12`, in base64 (`base64 -i cert.p12`) |
  | `MACOS_CERTIFICATE_PASSWORD` | the password of that `.p12` |
  | `NOTARY_KEY` | a key of the App Store Connect API: the text of its `.p8` file |
  | `NOTARY_KEY_ID` | the ID of that key |
  | `NOTARY_ISSUER_ID` | only for the key of a team: the issuer ID above the list of keys |
- After that, `.github/workflows/virustotal.yml` has VirusTotal scan the three downloads and the programs and libraries in them (`tools/virustotal.py`), and
  adds a table with links to the reports to the end of the release's text; the reviewers of RecompLauncher look at it. It takes about 15 minutes. For a
  trial the table is in the summary of the run. It needs the secret `VIRUSTOTAL_API_KEY`, the key of an account at virustotal.com; without it, it only
  warns. To scan a release again: Actions, VirusTotal, Run workflow, with its tag. Large programs made with Godot sometimes get a flag or two from
  scanners that guess; those are worth reporting to them as false.
- To see the page without a release, start from the source with `-- --fake-update=0.9.0`. To try a whole update, export two versions, serve the newer one
  and a `latest.json` like GitHub's from your own computer, and start the older with `-- --update-test=<address of latest.json>`. `tools/update_test.py` does all
  this with the folders of two apps; before a release, the build does it on Windows and Linux with the latest release and the new version.
- Two scanners at VirusTotal, Trapmine and Gridinsoft, flag `SeaLegends.exe`. They flag Godot's own program for Windows in the same way, before anything of ours
  is in it ([report](https://www.virustotal.com/gui/file/582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb), December 2026).

## RecompLauncher

[RecompLauncher](https://recomplauncher.com) installs, updates and starts ports like this one. `recomplauncher.json` tells it how, after its
[guide](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md). The file lies beside the program in every download; `build.yml` puts it there.

- The player picks the folder with `SCENE.RES`. The launcher then runs the port without a window, with `-- --prepare --game=<folder>`: every file is compared
  with the known original (`game/src/recomp_launcher.gd`), and a wrong copy is refused with the reason. This takes a second or two and is repeated after each update.
- Play passes `-- --play --game=<folder>`: the game starts at once, without the start screen. If the copy is not usable any more, the start screen says so.
- Everything the port writes goes to the folder in `RECOMPLAUNCHER_DATA` (`game/src/home.gd`), `cache` in it for the painted pictures. Only Godot's
  own shader cache stays in the usual place. `-- --data=<folder>` does the same without the launcher.
- The launcher's page of the game has the settings for picture, sound and language. It writes them to `settings.cfg` before the game starts. When a key, its
  values or its default change in `game/src/settings.gd`, change them in `recomplauncher.json` too; `tests/recomp_launcher.gd` compares the keys and defaults.
- With `RECOMPLAUNCHER` set the port does not look for updates, because the launcher brings them. From the launcher's Big Picture mode the game is
  full screen until the player changes that.
- To try it: put `recomplauncher.json` beside a built app, and in RecompLauncher turn on Settings, Developers, Developer tools and choose "Add a build".
- It installs from the releases of a public repository. Until there is one, and the game is
  [submitted](https://recomplauncher.com/submit?platform=pc), players do not find it there.

## The web page

`docs/index.html` is https://petterruud.github.io/sea-legends/. `.github/workflows/pages.yml` publishes it with `docs/images/` and `docs/fonts/`, and nothing
else of `docs/`, when one of them changes on `main`. That needs Settings, Pages, Source: GitHub Actions, and a public repository.

- A new version needs no change: the page asks GitHub for the latest release and finds the three files by how their names end. Drafts and pre-releases do not
  count. Before the first release the downloads are not links.
- It loads nothing from others. Look at it from a web server (`python3 -m http.server -d docs`); opened as a file, some browsers leave out the font.
- `share.jpg` is what others show with a link to the page, 1200 x 630. `art/web_painting.py` makes the painting at the top.
- The icon is that of the app: `art/app_icon.py` makes all of them, `game/data/icon.png` for Windows and Linux, `icon_mac.png` with a Mac's margins.

## Art

Large pictures are imported as Basis Universal, with `rdo_quality_loss` 1: a quarter smaller in the download than with 0, and no difference to see. Small ones
are lossy WebP. Only pictures that hold numbers, such as the clouds, stay lossless.

Each file in `art/` makes one part of `game/data/`; what it needs and how to start it is written at its top. Where pictures, models and fonts come from, and
their licences, is in the `license.txt` beside them. The pictures in the README are in `docs/images/`: only our own ships, sea, land, maps and windows.

## Documentation

- [docs/runtime.md](docs/runtime.md): how the port works
- [docs/changes.md](docs/changes.md): everything that is different from the original, for players
- [docs/findings.md](docs/findings.md): what is known about the original, and how it is decompiled
- [docs/formats.md](docs/formats.md): its files
- [docs/bugs.md](docs/bugs.md): mistakes in its code and what was done about them
- [docs/scripts.md](docs/scripts.md): its script language
