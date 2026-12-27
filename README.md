<h1 align="center">Push 推, four seconds ahead</h1>

<p align="center">An unofficial fan page for <em>Push</em> (2009). You are on a wet Hong Kong street at night,<br>
holding a sheet of paper that is four seconds ahead of it.</p>

<p align="center"><a href="https://guinacio.github.io/push-landing/"><strong>Open the page</strong></a> · best with sound on</p>

<p align="center"><a href="https://guinacio.github.io/push-landing/"><img src="docs/screenshots/street.jpg" alt="The street at night: neon signs, rain, a taxi and the crowd, with the sheet of paper on the right" width="100%"></a></p>

## What you can do

Nine shops, one for each ability in the film.

| Shop | What you do there |
|---|---|
| 睇 Watchers | See what the sheet draws before it happens, and open Cassie's sketchbook |
| 搬 Movers | Push a stack of boxes without touching it |
| 推 Pushers | Put a thought in the street's head |
| 遮 Shadows | Open an umbrella and the sheet goes blank |
| 聞 Sniffs | Ask an object where it has been |
| 換 Shifters | Find the real gold cat |
| 嗌 Bleeders | Hold to scream until the glass goes |
| 補 Stitches | Pull the thread and mend it |
| 抹 Wipers | Wipe the whole night off the glass |

| | |
|:---:|:---:|
| ![Two steamed glass doors marked push](docs/screenshots/doors.jpg) The way in | ![The watch shop under a green sign](docs/screenshots/watchers.jpg) Watchers |
| ![Five gold cats in the money exchange window](docs/screenshots/shifters.jpg) Shifters | ![A pink karaoke entrance with bottles on the step](docs/screenshots/bleeders.jpg) Bleeders |
| ![A dried seafood shop](docs/screenshots/sniffs.jpg) Sniffs | ![A sketchbook open on a pencil drawing](docs/screenshots/sketchbook.jpg) Cassie's sketchbook |

## Cassie's sketchbook

Write what you are deciding and watch it drawn, stroke by stroke, in rough coloured pencil. Change your mind and the next
page answers the one before: something comes back, something gets crossed out.

Claude (Opus 5.6) writes each stroke as a line of text and the page draws it, so there is no image model and no
picture is made on a server. What you write is sent to Anthropic, who may keep it 30 days. The page keeps your drawings in your
browser only. It has a daily and a monthly spending limit, so some days it may stop drawing early.

## Run it locally

It is a static site with no build step. Serve the folder and open it:

```
python -m http.server 8123 --bind 127.0.0.1
```

then <http://127.0.0.1:8123/>. Any static host will do, GitHub Pages included. All paths are relative.

| Address | What it does |
|---|---|
| `/?pictures` | the picture edition, which browsers without WebGL 2 get by themselves |
| `/?debug` | puts the running page on `window.app` |

## How it works

Rapier runs the street's physics twice: `now`, and a copy 240 steps further on. The sheet draws the copy, twelve times a
second, from the same geometry as the street, through a shader that thinks it is a ballpoint. Blue ink stays as it is,
red ink is about to change, brown ink already has. Crowd, tram and signs are pure functions of time, so the sheet can ask
where they will be.

| | |
|---|---|
| `js/main.js` | the page without the street: words, sheet, sound, and what you pressed too early |
| `js/pictures.js` | the street in pictures: what you see first, and what stays if the live one cannot come |
| `js/live.js` | the live street: boot, the frame, input |
| `js/time.js` | the two physics worlds |
| `js/street.js`, `js/shaders.js`, `js/post.js` | drawing the street |
| `js/rain.js`, `js/glass.js`, `js/steam.js` | rain and the lights that show it, glass that breaks and mends, glass you can write on |
| `js/ink.js`, `js/sheet.js` | drawing the sheet |
| `js/scroll.js`, `js/walk.js` | scroll bar to street, street to camera |
| `js/cast.js`, `js/lights.js` | what moves, what flickers |
| `js/crowd.js`, `js/paths.js`, `js/wardrobe.js`, `js/people.js` | who is out tonight, where they walk, what they wear, how they stand |
| `js/stops/` | one file per stop; the interface is at the top of `index.js` |
| `js/sound.js`, `js/deck.js` | the score, the street's noise, your own tape, the film's score |
| `tools/` | everything the assets were made with, and `check.py` |

`PLAN.md` has the idea, the contracts and the sources for the facts.

## The notebook's service

New pages come from a small service that is not in this repository; its address is the first line of `assets/book.json`,
together with the name, the cover, the words and the first pages. It only answers the published page and a local server on
port 8123. Without it the sketchbook opens and can be leafed through. `tools/book_check.py` checks it against a stand-in.

## Checking it

`tools/check.py` drives the page in a real browser and tries every fault that was once found on it again: Push pressed
too early, a box that must land where it was drawn, a lost graphics chip, no JavaScript, and so on.

```
uv run --no-project --with playwright python -X utf8 tools/check.py
```

`node tools/crowd-test.mjs` walks the crowd through nine hundred visits without a browser, about eight minutes, and
complains if anybody jumps, or is not where the sheet said they would be.

## Rebuilding the assets

Only needed to change them. `tools/blender/street.py` builds and bakes the street (Blender 5.2, headless), `tools/pack.py`
turns the bake and the pictures into textures, `tools/audio/master.py` makes the audio from raw takes,
`tools/fonts.sh` subsets the fonts, `tools/vendor.mjs` bundles the libraries, `tools/stills.py` photographs the running
page for the picture edition. Each one says at the top how it is run.

## Whose is what

The street, the models, the pictures, the music, the sounds and the words were made for this page. Nothing in this
repository comes from the film or its soundtrack. The pictures and raw audio takes were generated with Codex; the models
and the light were made in Blender.

The last sheet can play the film's real score. It comes from its composer's own YouTube channel, in YouTube's player, and
YouTube is not contacted until you ask for it. Your own tape is played by your browser and never leaves it.

three.js (MIT) and Rapier (Apache 2.0) are in `vendor/` with their licences. The typefaces, Besley, Chiron Sung HK,
Reenie Beanie and Iansui here, and others painted into the shop signs, are under the SIL Open Font License 1.1.

*Push* belongs to its owners, who have nothing to do with this.
