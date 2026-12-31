# Engine: everything you can use in film.js

`import {...} from './engine/stage.js'` gives all names on this page. One unit = one big block. The ground of an island is y = 0, a person is about 2.2 tall. x to the right, y up, z towards you.

## film(cv, W, H, q, {...})
| Field | What |
|---|---|
| `dur`, `cuts` | seconds; start of each shot, `cuts[0]` = 0 |
| `handle`, `cover` | '@you' (or ''), second for the cover picture |
| `wall` | 3 to 6 colours: blocks fill the screen at the start and end, so the film loops. Leave out for none |
| `changes` | `{into, kind, at:[x,y], word, len, col:[r,g,b]}`; `at` = where a heart or the gold opens (0 to 1, y up), `word` = number of the word for kind 'word' (else the last word before the cut) |
| `words` | `{t, s, style, x, y, d, w, out, shot, follow}`. x,y -1 to 1 on screen (best y .40 to .50), `d` distance from the lens (beyond the person = they stand in front), `w` share of the width (at most .74), `out` second it bursts, `follow:true` = moves with the camera. It stays to the end of its shot otherwise |
| `hits` | `{t, kind:'boom'}` or `'shine'`: extra sounds |
| `world(R, root, add, h)` | build once, return `A` with everything you want to move. `add(object, x, y, z, turn, scale)` |
| `shots` | one function per shot: `(u, t, A, h) => ({...})`, u = seconds since its cut, t = seconds of the film |

A shot runs for every picture: **only from u and t, never from the picture before** (no counters, no Math.random).

## What a shot returns
`look` light and sky; `cam:{pos,at,fov:50,roll:0}`; `lights:[{p:[x,y,z], r:9, c:'#ffc080', i:3}]` up to 6, one near every face; `mirror:-10` reflection in water at this height; `shadow:16` half size of the area with sun shadows, `shadowAt:[x,y,z]` its middle; `flash:0..1` lightning; `wordLight` (.42); `grey:[x, softness, 1, 0]` everything right of x is black and white (move x and the colour floods in).

`look('dusk', {sunI:2})`: `day morning sunset dusk night moon storm festival`. Options: `skyT skyM skyH` sky top, middle, horizon; `sun:[x,y,z]` direction to the sun; `sunC sunI`; `ambT ambB ambI` light from above, below; `lamp` glow of lamps; `stars`; `sunSize` disc in the sky, `moon:1`; `fogA`; `exp` brightness; `sat`. `mixLook(a, b, 0..1)` day to night in one shot.

## h
`h.hide(a,b)` in world: off until a shot calls `h.show(a)` or `h.put(person, x, z, turn, y)`. `h.hold(boy.aL.hand, lamp)` after `pose`: the thing hangs straight down.

## People (fine cubes, 40 to the metre)
`new Person(R, girl true/false, {skin, hair, eyes, brow, lip, top, top2 (inner), trim, bottom, bottom2, stole (0 = none), veil (0 = none), turban:'#colour', beard:'#colour', mous:1, glasses:1, bun:1, braid:0, flowers:0, veilCap:'#colour', grey:1, plain:1, seed})`. Add `p.root`. `guest(R, 0..9)` = ten ready ones: uncles in turbans, grandmother, grandfather, aunts, two children (8, 9). `p.root.scale.setScalar(.72)` makes a child.
Turn: 0 looks at you, `Math.PI/2` to the right, `-Math.PI/2` to the left, `Math.PI` away.
`p.pose(t, {walk:t*9, amp:.5, aL:[-1.3,.1], aR:[-1.3,-.1], eL, eR (elbows, 0 straight, -1 bent), knee, yaw, pitch, tilt, lean, leg:-1.45, hip:-.1, wind:.6, face:{m:'smile', happy:true, sad:1, mad:1, blink:0..1, look:-1..1, up}})`. Arms: first number 0 hangs, -1.5 forward, -2.7 up; second = sideways. `walk` fast with `amp:.95` = running. `leg:-1.45, knee:1.35` sits. Mouths: `smile big o flat grit`.

## Things (all `(R, options)`)
`island {seed, path:1 or -1, r:10, s:.125 cube size, g1, g2, g3, flowers, nf, vines}` · `haveli` two-floor house, front to -x (`{half:1}` = coarse, for far away) · `house` simple hut · `tree {seed, s:.22 size, n:44, c1, c2, c3 leaf colours}` · `cloud (R, seed, width)` · `sea (R, colour)` put it at y -10 · `mountains` · `lampPost` · `fence (R, length in cubes)` · `crate` · `cart` · `pots` · `charpai` · `clothes` washing line, `.at(t, wind)` · `cow` `.at(t)` · `hen (R, colour)` · `kite (R, c1, c2)` `.at(t)` · `dhol` · `board` dark board to put words on · `bridgeRow (i, height)` list for `cubes` · `lantern` in a hand · `lights (R, [from], [to], count, sag, colours, flags)` · `balloon (R, [3 colours])` · `boat (R, colour)` · `windmill` turn `.fan.rotation.x` · `crane` · `wave (R, seed, {w,h})` · `arch {s}` flowers · `fall (R, height)` water, call `.at(t)` · `waterLamps (R, count, {x:[..], z:[..]})` call `.at(t,0,null)` · `skyLamp (R, size)` · `bird` call `.at(t)` · `firework (R, colours)`: `const go=f.burst(second)` once, `go(t)` each picture · `petals fireflies rain snow (R)`: `.at(t)`, keep `.position` near the action.

**The same thing again costs nothing:** `twin(thing)` is a second one from the same cubes. Use it for lamps, crates, far islands. Put someone living their life into every wide shot: a cow, washing in the wind, a grandmother clapping.

## Voxel models: build your own things
The way MagicaVoxel works, but in code. A model is a grid of small cubes with a colour list.
```js
const v = new VX(30, 24, 30, {wall:{c:'#ffe3ad', v:.035}, roof:{c:'#cf4532', v:.08}, lamp:{c:'#ffcb72', l:1}});   // v = how much single cubes differ, l:1 = glows
v.rbox(3,0,3, 24,14,24, 'wall', 2);                                   // x, y, z, width, height, depth, colour, rounding
v.cyl(15,15, 14,24, 15,2, (x,y,z)=> y%3 ? 'roof' : 'wall');           // middle x z, from y to y, radius below, above. a function of x,y,z = pattern
v.box(13,0,26, 4,8,1, 0); v.box(7,6,26, 3,3,1, 'lamp');               // 0 carves away
const hut = v.obj(R, {scale:.1, at:[-1.5,0,-1.5]});                   // scale = size of one cube
```
More tools: `ell` (ball), `tube` (branch, rope), `paint` (recolour what is there), `mirrorX`, `stamp` (another model into this one), `half()` (coarse copy for far away), `obj(R, {chunk:44})` for models over 80 cubes.
- **Cube size:** people .025, small things .06 to .1, houses .1, ground .125, far things .3 to 1. The nearer to the lens, the finer.
- **Three layers:** big shape, then trim (bands, frames, borders), then small signs of life (pots, creeper, buttons).
- House lamps wash a wall out: `for(const q of v.t) if(q&&q.l) q.l = 20`.

## .vox files (MagicaVoxel)
- **Into the film:** put the file into `my-film/vox/`, then `const v = await loadVox('../vox/castle.vox')` in `world` (make it `async world(...)`), then `v.obj(R, {scale:.1, at:[-v.nx*.05, 0, -v.nz*.05]})`. Turned parts, many parts and glowing colours come along.
- Look first: `python tools/vox.py look castle.vox` gives a picture, its size and its number of colours.
- **Out of the skill:** `python tools/vox.py save my-models cow boy` writes our models as .vox to repaint by hand; `list` shows all names. Five lie ready in `engine/models/`. People come in several parts, with the face as cubes.
- Checked with two readers of our own (`vox.py test`). **Not opened in the real MagicaVoxel yet:** tell the user so when they want to work there.
- Somebody else's model: read its licence before it goes into a film. Never take models or textures out of the game.

## Other ways to build
```js
// free boxes: x, y (bottom), z, width, height, depth, colour, material
const b = new Boxes(); b.add(0,0,0, 1,.2,1, '#7a4526', M.WOOD); b.add(0,.2,0, .5,.6,.5, '#ffcf7a', M.LAMP, {uv:1}); const table = b.obj(R, {pix:10});
// bigger blocks with painted textures
const v = new Vox(20,12,20, {w:{c:'#fff0d2',v:.06,m:M.BRICK}, l:{c:'#ffcf7a',m:M.LAMP,l:12}}); v.box(2,0,2, 16,8,16, 'w'); v.box(4,3,17, 3,3,1, 'l'); v.box(8,0,17, 3,5,1, 0); const hut = v.obj(R, {scale:.25, at:[-2.5,0,-2.5], pix:6});
// cubes that fly together and apart: from second a, until second b (null = stays)
const pile = cubes(R, [{p:[0,.5,0], s:1, c:'#d29452', m:M.WOOD, d:.2}], {spread:7, inDur:.4}); pile.at(t, 3.2, null);
```
Materials: `PLAIN WOOD GRASS STONE LEAF CLOTH LAMP WATER SAND ROOF BRICK METAL DIRT`. In `Vox`, `v` = how much the colour varies, `l` = light 1 to 15. `ObjectParent = new T.Object3D()` groups things. Three.js helpers are in `T`.
A thing of 20 to 80 cubes per side with 4 to 8 colours looks right next to the others. Give it a lamp or a bright edge.

## Moving
`lerp(a,b,k)`, `mix3(p,q,k)` for points, `ss(a,b,x)` soft 0 to 1, `eIO` slow-fast-slow, `eO` lands softly, `eI` starts softly, `clamp`. Start camera moves a little before the cut, `ss(-.3, 2.6, u)`, so nothing stands dead still.

## Camera, learned the hard way
- At fov 50 the picture is only .52 x distance wide. Two people side by side need 7 or more away.
- Keep lamp posts 2.5 off the straight line from lens to person, and away from the lens (they burn the picture).
- Low camera over water: tilt less than 20 degrees or the water leaves the frame.
- Handle top right (y above .75 on screen) and Instagram's buttons at the lower right stay free.
- Faces: turn people about 20 degrees to the lens. Exactly from the side the eyes vanish.
