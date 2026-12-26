# PUSH 推 : Four seconds ahead

An unofficial fan page for *Push* (2009). Plan, contracts and decisions.

## The idea

**You are on a wet Hong Kong street with a sheet of paper that is four seconds ahead of it.**

The street is live 3D. The sheet is a ballpoint drawing of the same street, four seconds from now, and it is
not faked: the page runs the physics twice, once for now and once for later. A tram appears on the paper, then it
hits you. Aim at a stack of boxes and the paper redraws itself with the boxes down, **before you click**,
because the film's best rule is that Watchers see decisions, not actions. Change your mind and it changes back.

Blue ink is what stays. Red ink is what is about to happen. No tutorial needed.

The street is nine shops. Each is a front for one kind of person hiding in plain sight, which is what you would
do in Hong Kong: Movers run a removals firm, Bleeders run the karaoke, Wipers do the dry cleaning. Each shop lends
you its ability, and each one interferes with the paper in its own way. That is the whole page.

### Why this one

| Sketch | Verdict |
|---|---|
| **A tenement**: nine floors, nine abilities, scroll is the lift | Very Hong Kong, but the abilities become nine unrelated rooms. A list with wallpaper. |
| **The page reads your mind**: a mentalist act, forced choices, copy that edits itself | Sharp, but it is only one ability (Pushers), and no street. Kept as one shop. |
| **A street with a paper that is four seconds early** | One object, one rule, and every other ability is something you can do *to that rule*. Only fits this film. Chosen. |

### Every ability is something you do to the paper

| Shop | Verb | Ability | On the street | On the paper |
|---|---|---|---|---|
| Watch shop | 睇 | Watcher: sees the future | a tram is coming | shows it four seconds early |
| Removals firm | 搬 | Mover: moves things by thought | shove boxes, stools, a trolley | redraws when you *aim* |
| Sales office | 推 | Pusher: plants a thought | give the crowd an idea ("It has stopped raining") | knows what they will do, not what they think |
| Umbrella shop | 遮 | Shadow: hides things from the others | open umbrellas over things | goes blank underneath |
| Dried seafood | 聞 | Sniff: reads where a thing has been | pick something up | runs backwards, in brown ink, showing what you really did |
| Money changer | 換 | Shifter: makes one thing look like another | five gold cats, one real | draws what things truly are |
| Karaoke | 嗌 | Bleeder: screams | hold to scream, glass goes | draws the splinters first |
| Tailor | 補 | Stitch: puts back together | pull the thread, the glass un-breaks | the red lines go home |
| Dry cleaner | 抹 | Wiper: removes memories | wipe the steam | forgets you were here |

Then the end of the street. The paper looks further than four seconds: the signs go out one by one, which is what
actually happened to Hong Kong's neon after the film was shot there. You push, and they come back on. They are all
still lit, for 111 minutes, whenever someone presses play. The page's point of view: the best special effect in
*Push* is the street, and the film is now a record of it.

### The door

Every glass door in Hong Kong already has the title on it: 推 PUSH. So the first screen is a café door from the
inside, steamed up, with the word written in the condensation by a finger. Through the strokes you see the street
sharp; everywhere else it is a blur of neon. You can wipe the glass yourself. Two leaves, two choices:
**push** (sound) or **push gently** (no sound). The sheet has already drawn you doing it.

## Page order

0 Door · 1 Watchers · 2 Movers · 3 Pushers · 4 Shadows · 5 Sniffs · 6 Shifters · 7 Bleeders · 8 Stitches ·
9 Wipers · 10 The far look (lights out, lights on) · Credits, facts, links, unofficial notice.

Native vertical scroll, no hijack. Each stop has a dwell (camera still, you play) and a walk (camera travels).

## Look

- **Street**: colour comes only from things that glow. Red, tram green, tungsten, cold tube white, a little magenta
  at the karaoke. Real pavers, mosaic tiles, air-con boxes, railings, shutters, removal-firm stencils.
- **Sheet**: 原稿紙, the green-ruled manuscript paper Hong Kong pupils write compositions on. One character per
  square, which gives the page its type system: the nine verbs, huge, one to a box. All copy lives on the sheet.
  There are no cards, no floating widgets. The sound switch is a line on the sheet with the answer ringed in pen;
  the map is nine squares along its edge.
- **Ink**: blue ballpoint #1f3a9e, red #d0202a, past in brown #7a4a21. Paper #eef1ea, ruling #7fb79a.
- **Neon lettering**: open-licensed Chinese faces turned into tube outlines in Blender, the way real signs double
  the stroke.

## Architecture

Static, no build step. ES modules + import map, everything vendored.

```
index.html            all copy, semantic, readable without JS
css/                  sheet, fallback edition
js/main.js            the page without the street: words, sheet, scroll, sound, and what was pressed too early
js/pictures.js        the street in pictures: seen first, and what stays if the live one cannot come
js/live.js            the live street, loaded on top: boot, the frame, input
js/time.js            the clock: Rapier world now / world ahead, fork, fast-forward, history
js/street.js          geometry, materials, pools of things posed as functions of t
js/shaders.js         one lighting model for static / dynamic / ground / neon / people
js/crowd.js           who walks where and what is on their mind; paths, wardrobe and people beside it
js/rain.js glass.js steam.js   weather, windows that break and mend, windows you can write on
js/ink.js             G-buffer → ballpoint
js/post.js            bloom, grade
js/sound.js           score, ambience, spatial effects
js/stops/*.js         one file per shop: enter, leave, aim, act
vendor/               three, rapier
assets/               street.bin, props.bin (own gzipped format), lightmaps, textures, audio, stills
tools/                Blender, audio and capture scripts (not loaded by the page)
```

**Frozen contracts**

- World: metres, Y up. The street runs along **-Z**; door at z=0, x<0 is the left pavement.
- `pose(t)`: anything that moves without physics is a pure function of time, so it can be posed at now and now+4.
- Physics: fixed 1/60 step. `ahead` = snapshot of `now` stepped 240 times. Same binary, same input, same result.
  The drawing is therefore right by construction unless you interfere.
- Lighting: albedo x baked irradiance (`lm_on`, `lm_off`, gamma-encoded) for the street; a baked ambient-cube strip
  for things that move. Wet ground is a live planar reflection.
- Each stop implements the interface at the top of `js/stops/index.js`. Whatever can be done to the street with a
  pointer also has a button on the sheet, so everything works from a keyboard.
- `forget()`: every stop can be put back as it was when you first walked up, which is what the Wipers do.

## The notebook

Behind the watch shop: say what you are turning over, and a pencil draws one way it could go. Change your mind and a new
page answers the old one: something comes back, something on the old page is crossed out. Pages stay in the visitor's browser.

```
assets/book.json      whose book it is: name, cover, every word of the interface, where to find help, the first pages. Ships neutral.
js/book/hand.js       the stroke language, version 1. A copy of sketch-service/contract/hand.js: change it there, copy it here
js/book/letters.js    our own single-stroke alphabet      js/book/pencil.js   mark -> pulls of a hand -> wax on the paper's tooth
js/book/leaf.js       one page, at once or as it arrives  js/book/words.js    your question, written out while you wait
js/book/ask.js        the call to the service             js/book/pages.js    your pages, in this browser
js/book/book.js       the notebook itself
```

- **It knows nothing of the street** and the street nothing of it: `main.js` opens it, so it works in the picture edition too.
- **Nothing from the model is trusted.** The service reads each line and writes it again, the page reads it again, and only
  strokes and words in our own alphabet can come out. No markup exists in the language.
- **The drawing style is not in this repo.** It is in the service, in the site's file, because anything here can be read by any visitor.
- **Turning a page and drawing it again are two things.** `show(i)` turns; `fit()` only redraws, so a window that changes size
  never changes what you were answering or what you were told.
- **Help is beside every "not now"**, not only beside the answers the service recognises as a crisis: it can miss one.
- Without the service, or past its budget, the old pages are all still there and the notebook says so.

## Sound map

- **At the door**: silence until a leaf is pushed. Then the street rushes in with the bell.
- **Bed**: rain, city; both change under an umbrella, and duck after a scream.
- **Placed in the street** (HRTF panners at the shops): clocks, mahjong upstairs, sewing machine, laundry drums,
  karaoke through a wall, neon hum, and the pedestrian-crossing ticker, which is synthesised.
- **Score**: D minor, 78 bpm. Street groove → run (Movers, Bleeders) → hush (Shadows, Sniffs, Wipers) →
  out / on for the ending. Crossfaded on the beat; filtered by what you do.
- **The pen** scratches whenever the future changes. It is the sound of a decision.

Tools: Codex `audiogen` for music, ambience and foley; WebAudio synthesis for the crossing, tinnitus and neon hum.

## Budget

| | Target |
|---|---|
| First screen | < 700 KB before the door is usable to look at |
| Street geometry + textures | < 9 MB |
| Audio | < 9 MB, streamed in after the door |
| Code + fonts | < 1.6 MB transferred |
| Whole site | < 25 MB |
| Frame rate | 60 fps at 1280x800 on the RTX 3050 |
| API spend | < 5 USD (goal: 0, images come from the Codex plan) |

## Facts used (verified)

- 2009; US release 6 February 2009; 111 minutes; dir. Paul McGuigan; written by David Bourla; score Neil Davidge;
  photography Peter Sova; Chris Evans, Dakota Fanning, Camilla Belle, Djimon Hounsou. (Wikipedia; SF Encyclopedia)
- Shot in Hong Kong, on its streets, partly with hidden cameras. (Irish Times; IMDb trivia, so worded with care)
- 23% on Rotten Tomatoes. (Wikipedia)
- Ability classes. (Wikipedia; SF Encyclopedia; Moria; Fandom's list of nine)
- Neon: the Buildings Department counted about 120,000 signboards of all kinds in 2011 and keeps no neon count; a
  2022 survey by Tetra Neon Exchange, unfinished, found about 400 neon signs. (Hong Kong Free Press, 16 April 2023)

## Originality rule

No stills, poster, logo, footage, quotes, likenesses, characters, scenes, props, lyrics or melodies from the film.
The street, shops, drawings, people, copy and music are ours. In particular: the paper is not a sketchbook and
nobody on this street is from the film.

## Quality gate

Screens at 1280x800 and 390x844, several rounds; keyboard pass; reduced motion; WebGL off; console clean; site
weight; frame times on the real GPU; audio measured for loudness, clipping and seams; then a fresh reviewer.
