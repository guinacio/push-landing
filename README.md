# Push 推, four seconds ahead

An unofficial fan page for *Push* (2009). You are on a wet Hong Kong street at night, holding a sheet of paper that
is four seconds ahead of it.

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

## The notebook

In the watch shop. New pages need the small service in the `sketch-service` repo beside this one (its README says how to run
it); its address is the first line of `assets/book.json`, together with the name, the cover, the words and the first pages.
Without it the notebook opens and can be leafed through. `tools/book_check.py` checks it against a stand-in, for free.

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
