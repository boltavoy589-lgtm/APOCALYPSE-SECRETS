# Guts — 2-kun: proptlar to'plami

Rasm/video AI vositalari (Midjourney, Flux, Kling, Runway, Pika va boshqalar) uchun tayyor proptlar.
Proptlar inglizcha (vositalar shunda yaxshi ishlaydi), izohlar o'zbekcha.

## 1. Qahramon (doim bir xil qolishi uchun)
**Asosiy prompt (har sahnaga qo'shing):**
```
Guts, 17-year-old boy, short messy black hair with uneven fringe, tan skin, dark brown eyes, serious tired expression,
grey oversized hoodie with drawstrings, black cargo pants, white and grey high-top sneakers, black tactical backpack,
2D anime style, flat cel shading, thick clean outlines, muted dark palette, post-apocalyptic mood, full body, head to toe visible
```
**Salbiy prompt:** `blurry, extra fingers, deformed hands, different hairstyle, different outfit, text, watermark, 3d render, photo, realistic`

Maslahat: qahramon jadvalini (character sheet) reference sifatida bering (Midjourney `--cref`, Flux Kontext, Kling "Elements").

## 2. Sahna proptlari (16:9, kechki/tong yorug'ligi, 2D anime)
| # | Sahna | Rasm prompti | Harakat prompti (image-to-video) |
|---|-------|--------------|----------------------------------|
| 1 | Tong, deraza | `[Guts], standing full body beside a large apartment window, dawn sky orange and purple, ruined city skyline with thin smoke columns, tiny silhouettes of zombies far below, dark room` | `slow push-in, hair gently swaying, smoke drifting, window lights flickering, blink once` |
| 2 | Suv | `[Guts] full body in a dim kitchen, three large water jugs and small bottles on a counter, tap dripping, glowing blue water` | `water drop falls from tap, jug light pulses, subtle camera push` |
| 3 | Olov yoqma | `[Guts] full body in a dark room, three tin cans on a small table, big red "no fire" sign with flame glowing in the air, dim window with orange glow outside` | `red sign pulses, flame flickers, hair sway, slow zoom` |
| 4 | Radio | `[Guts] crouching beside a table with a small battery radio, green waveform above it, dark room, worried face` | `waveform bars animate, antenna vibrates, light static flicker` |
| 5 | Jarohat | `[Guts] full body, first-aid kit with red cross and soap on a counter, sink with dripping tap, warm lamp light` | `soap bubbles float up, drops fall, red cross glow pulse` |
| 6 | Shovqin | `[Guts] crouching quietly, big muted-speaker icon, window showing red sunset street with zombie silhouettes` | `sound rings expand silently, zombies sway slowly, tense blink` |
| 7 | Yo'l rejasi | `[Guts] full body beside a table with a paper map, two routes drawn: green main and orange backup, pins` | `routes draw themselves line by line, pin bounces` |
| 8 | Jamoa | `[Guts] full body in apartment corridor with three doors, middle door opens with warm light, speech bubbles above` | `door swings open, light spills, bubbles pop in` |
| 9 | Yugurish | `[Guts] full body sprinting right along a ruined street at dusk, red sky, burning skyline, zombies chasing far behind` | `parallax scrolling buildings, speed lines, dust puffs, camera shake, hair and hoodie flutter` |
| 10 | Tom | `back view of [Guts] on a rooftop at night, big moon, ruined city with small fires, stars` | `stars twinkle, fires flicker, slow push-in, hair moves in the wind` |

## 3. Yuz ifodalari (portret kartochkalar)
- `close-up portrait of [Guts], frightened wide eyes, open mouth, sweat drop, 2D anime, dark background`
- `close-up portrait of [Guts], serious determined stare, slight frown, 2D anime, dark background`
Harakat: `slow blink, hair strands sway, slight head tilt`.

## 4. Ovoz (diktor)
- Til: o'zbek. Ohang: past, tinch, jiddiy; tezlik biroz sekin (-3%).
- Vositalar: Edge TTS `uz-UZ-SardorNeural` (erkak) yoki `uz-UZ-MadinaNeural` (ayol), zaxirada Google TTS `uz`.
- Prompt (ovoz agentiga): `Narrate in Uzbek as Guts, a tired but calm survivor. Short sentences. Slight pause after each rule. No theatrics.`

## 5. Musiqa/ovoz effektlari
`dark ambient drone, low strings, distant wind, subtle heartbeat in chase scenes, soft footsteps, no melody, 60 BPM`
