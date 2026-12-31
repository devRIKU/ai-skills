# Block song edit (Minecraft style)

Apna gaana do, kahani batao, aur AI poora block-world edit code se bana dega. Blender nahi chahiye, game bhi nahi chahiye.

## Kya chahiye
- Computer (Windows, Mac ya Linux), phone nahi
- Claude Code ya Codex (jo files bana sake aur commands chala sake)
- Python 3.9 ya naya (python.org). Windows par install karte waqt **Add python.exe to PATH** par tick karo
- Kareeb 1.5 GB khaali jagah aur pehli baar internet

## Lagana (ek baar)
Sabse aasaan: zip ko project folder mein rakho aur Claude Code ya Codex ko bolo:

> block-song-edit.zip ko unzip karke skill ki tarah install karo, phir uska check chalao.

Khud karna ho to zip kholo aur `block-song-edit` folder yahan rakho:

| App | Folder |
|---|---|
| Claude Code | `.claude/skills/` (home folder mein, ya sirf ek project ke liye project folder mein) |
| Codex | `.agents/skills/` (home folder mein, ya project folder mein) |

Phir app dobara kholo.

## Banana
Bas itna likho:

> Block song edit banao. Gaana: mera-gaana.mp3. Kahani: ek ladka barish mein apni bahan ko school se lene jaata hai. Handle: @mera.naam

AI tumse gaane ka hissa aur shabd poochega, kahani ki list dikhayega, phir photos, phir chhota preview. Jo pasand na aaye seedha bolo: "character chhote karo", "raat kar do", "yahan paani wala transition lagao". Theek lage to bolo "final banao".

Shabdon ka time sabse sahi tumhare kaan se aata hai: `tools/tap.html` browser mein kholo, gaana daalo aur har shabd par Space dabao. Do minute lagte hain.

## Kitna time
- Photo: 1 se 3 second. 23 second ka chhota preview: 10 se 15 minute (4-core computer, bina graphics card)
- 23 second ki 2K 60 fps reel: 2 se 3 ghante agar sirf processor chale (ek-ek photo ke time se nikala andaza). Achhe graphics card par kaafi kam ho sakta hai
- Beech mein ruk jaaye to wahi command dobara chalao, wahin se aage badhega

## Andar kya hai
- `starter/` 9 second ki chalti hui film, isi se shuru hota hai
- `example/` 23 second ki poori film (do tapu, ek pul, toofan), uski apni dhun aur dekhne ke liye `example-preview.mp4`
- `engine/`, `tools/`, `guide/`, `sounds/`

## Baareek cubes aur MagicaVoxel
Log, ghar, ped, gaay, sab chhote cubes se bane hain (voxel models), aur AI tumhari kahani ke liye naye models bhi bana sakta hai. Apna MagicaVoxel model (`.vox`) bhi film mein laga sakte ho, aur hamare models `.vox` mein nikaal sakte ho:

> Mera ghar.vox film mein laga do.

Abhi tak ye files asli MagicaVoxel app mein kholkar nahi dekhi gayi hain, sirf hamare do alag checks se nikli hain. Kisi aur ka model lagane se pehle uska licence dekh lo.

## Dhyan rakho
- Gaana uske banane walon ka hota hai. Instagram awaaz band kar sakta hai: wahi gaana Instagram ki music library se lagana sabse safe hai.
- Ye official Minecraft product nahi hai, aur Mojang ya Microsoft se juda ya unka approve kiya hua nahi hai. Game ki textures, sounds ya logo ismein nahi hain, tum bhi mat daalna.

Banaya: @letsdecode.shivam
