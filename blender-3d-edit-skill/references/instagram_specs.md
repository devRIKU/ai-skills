# Instagram Reels specs (checked December 2026)

What the platform accepts, and what `check_reel.py` enforces. Sources: the
Instagram Help Center pages *Reel size & aspect ratios* and *Record a reel*,
and Meta's publishing-API reference — see the links at the bottom.

| Spec | Value | Where it comes from |
|---|---|---|
| Aspect ratio | **9:16** recommended; 1.91:1 to 9:16 accepted | Help Center |
| Resolution | **1080 x 1920** recommended; minimum 720 px | Help Center minimum; 1080x1920 is the stored recommended frame |
| Frame rate | **30 fps** minimum (23-60 fps accepted by the API) | Help Center |
| Length | up to **20 minutes** in the app; **over 3 minutes is not recommended to new audiences** | Help Center |
| Length (publishing API) | 3 seconds to 15 minutes | Meta API reference |
| File size | 300 MB via the publishing API; no in-app figure published | Meta API reference |
| Container / codec | MP4 (MOV also fine), H.264, progressive, 4:2:0 | Meta API reference |
| Audio | AAC, mono or stereo | Meta API reference |
| Cover | 420 x 654 px (1:1.55) | Meta guidance |

## What this skill exports

`compose.py` already lands on the recommended column:

- 1080x1920, 30 fps, H.264 (`libx264`), `yuv420p`, CRF 18, `+faststart`
- AAC 192k, stereo/mono as the source is
- MP4

`check_reel.py` fails on: missing video, missing audio, wrong resolution,
wrong fps, or a duration over `--max-duration` (default 180 s — the reach
ceiling).

## Practical targets for this kind of edit

| Thing | Target |
|---|---|
| Length | 6-15 s (the reference reels are in this range) |
| Bitrate | 8-12 Mbps is plenty after Instagram's own re-encode; CRF 18 gets you there |
| Cover | a word or a hero frame at full contrast — export with `compose.py --cover` |
| First 0.5 s | must read without sound; the first word should land at or before 0.5 s |

## Upload notes

- A Reel is looped by default — end on a frame that leads back into the
  first one.
- Sound-on autoplay is the norm; the edit should still read with the audio
  muted (that is what the big word is for).
- If you also post to YouTube Shorts: same 9:16 frame, up to 3 minutes, 1080x1920.
  TikTok: 9:16, 1080x1920, and its own 10-minute cap.

## Sources

- Instagram Help Center — *Reel size & aspect ratios*:
  https://help.instagram.com/1038071743007909
- Instagram Help Center — *Record a reel on Instagram*:
  https://help.instagram.com/270447560766967
- Meta for Developers — *IG User Media (Reel specifications)*:
  https://developers.facebook.com/docs/instagram-platform/content-publishing
