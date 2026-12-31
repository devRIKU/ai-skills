---
name: block-song-edit
description: Makes Minecraft-style voxel song edits for Reels and Shorts (9:16, up to 2K 60 fps), completely in code - the words of the song build from cubes on the sung second, small people made of fine cubes act out a story in wide worlds, every scene changes with a visible block effect. No Blender, no game, no stock pictures. Can read and write MagicaVoxel .vox models. Use when the user asks for a Minecraft edit, voxel animation, block edit, lyric edit, song edit, or a short music film with block characters.
---

# Block song edit

You get a song (file) and a story from the user and give back a finished vertical film. Everything is drawn by code: WebGL in a hidden Chrome window. You write one file, `film.js`; the engine does light, shadow, water, blur, words and scene changes.

Talk to the user in their own language. Run every command with this skill's folder in front: `python "<skill folder>/tools/..."` (on Mac and Linux often `python3`). Quote paths, they may contain spaces.

## 0. Once per computer
`python tools/check.py` makes `~/.block-song-edit` with its own Python packages and a Chrome for drawing, and tests one picture. Nothing else on the computer changes. Tell the user before you run it (a few hundred MB). If the Chrome can't be downloaded, an installed Chrome or Edge is used; any other Chromium: set `BLOCK_CHROME` to its full path. No Python? Ask the user to install it from python.org first.

## 1. Ask, in one message
1. The song file, and which part (or let `tools/song.py SONG` find it: it prints the beat and the fullest 24 seconds).
2. The words of that part, exactly as sung.
3. The story in a line or two: who, where, what happens. No idea? Offer two, made from the words.
4. Their @handle for the corner.

15 to 30 seconds is right. The song belongs to its makers: remind the user once that Instagram may mute it, and that adding the same song from Instagram's own music library is the safe way. Don't write long pieces of the lyrics into chat.

## 2. New film
`python tools/new.py my-film` gives a folder with a running 9 second film in it. `--example` gives the big 23 second one instead: use it as a book of ideas, not as a start.

## 3. Second of every word
Words must land on the voice, within 0.1 s. Two ways:
- **By tapping (best, 2 minutes):** ask the user to open `tools/tap.html` in a browser, choose the song, paste the words and press Space on each one. It saves `words.json`.
- **By machine:** `python tools/check.py --words` once, then `python tools/words.py SONG lyrics.txt --from 33 --to 56`. Singing is hard for a machine: words marked `check` or `guess` need the user's ear.
You can't hear. Never say that a word sits right on the voice; say how it was timed and ask the user to listen.

## 4. Story sheet, before any code
One row per word: second, word, **what is seen**, place, light, camera, how the scene changes into the next. Rules that make these films work:
1. **One word, one picture.** What is sung is what is seen. Someone without sound must understand it.
2. **Small people, big world.** A whole person takes 10 to 35 % of the frame height. The rest is a full, lived-in set: house, trees, lamps, boats, far islands, and somebody doing their own thing (a cow, a grandmother clapping, washing in the wind). No faces that fill the frame.
3. **8 to 12 shots in 25 seconds,** one world seen from many sides in different light: sunset, night, moon, storm, morning.
4. **Every change of scene is another block effect** (section 6), never two alike in a row. A fast camera alone doesn't count, nobody sees it.
5. **Still, then fast.** Slow drift inside a shot, all speed in the change.
6. **Something breaks in the middle,** then it gets well again. Best picture on the last line.
7. **Loop:** the last picture leads into the first (`wall` does it by itself).
Own people, own places: don't rebuild another creator's scenes.
Show the user this sheet in short and get their yes.

## 5. Write film.js
Read `guide/ENGINE.md` (every part with its options, how to build voxel models, .vox files) and the starter film. What the story needs and the engine doesn't have, build from cubes with `VX`; a user's own .vox model goes in with `loadVox`. Order: world, people, one shot after the other, then words. Look at stills after each shot, not at the end.
- `python tools/render.py my-film stills 1.2,3.4` single pictures, 1 to 3 seconds each
- `python tools/render.py my-film sheet` every word and every change on one sheet: `my-film/stills/sheet.jpg`
- `python tools/render.py my-film size` how tall each person is (.10 to .35)
**Look at the pictures yourself** each time. Ask of every still: Can the word be read, clear of the handle? Is the person seen, or hidden by a lamp, a tree, a railing? Is anything in the ground, floating, cut off? Is the frame full? Could you name the change from one still?

## 6. Scene changes
`changes:[{into:2,kind:'columns'}]` = how the film changes into shot 2. Kinds: `word` (next world inside the letters), `flip` (all blocks turn over), `columns` (pillars drop), `water` (into the sea, up elsewhere), `heart` (pixel heart opens), `block` (the screen is one side of a turning block), `pixels` (grow, shrink), `gold` (burning cubes). Only the story's meaning picks the kind: sea = water, love = heart, time passing = flip.

## 7. Preview, then listen to the user
`python tools/mix.py my-film SONG --from 33` lays soft effects under the song (`--fx 0` = song only), then `python tools/render.py my-film preview` (540 x 960). Send it. Change what they say, and only that. Common wishes: another scene or time of day (change the `look`, the leaves, the ground), people too big (move the camera back), words too early (all `t` a little later), too dark (`ambI`, `exp` of the look up).

## 8. Final
On their yes: `python tools/render.py my-film final` (1440 x 2560, 60 fps; `--size 1080` and `--fps 30` are faster) and `cover`. Drawn by the processor alone, one 2K picture of a full scene takes about 4 to 7 seconds (measured on 4 cores), so count on 2 to 3 hours for 23 seconds of 2K 60 fps, and half of that at 30 fps. A graphics card should be much faster, but that depends on the computer: `render.py` prints how long is left. Tell the user before you start. It runs in pieces: after a stop, the same command goes on. Changed sound only: run `mix.py` and `final` again, the pictures are kept.
Check the finished file (length, size, sound track, a sheet of frames), then give the user `out/final.mp4` and `out/cover.jpg`.

## When something fails
- `The film does not start` + a line of film.js: a mistake in your code, fix it. Nothing about film.js: the browser. Try `--soft`, then `BLOCK_CHROME`.
- Black or empty picture: the camera stands inside something, or looks away. Pull it back.
- `voxel type` or `more than 255 colours`: a colour name in `VX` is wrong, or a .vox would get too many colours.
- Words on flowers or a busy wall can't be read: put `board(R)` behind them.
- Word grey at night: `wordLight:.6` in the shot. Word burnt out by a lamp: `.15`.
- Grey squares on the water: `mirror` must be the height of the sea.
- Very slow: `--parts 2` on small computers, close other programs.

Block look inspired by the game; not an official Minecraft product, not approved by or associated with Mojang or Microsoft. Don't use the game's own textures, sounds or logo.
