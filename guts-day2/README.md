# Guts — 2-kun (o'zbekcha, to'liq jonli 2D)

- `guts-2-kun-jonli.mp4` — jonlantirilgan video (qahramon to'liq bo'yi bilan, soch tebranishi, ko'z qisish, parallaks fonlar, effektlar, fon ovozi). Diktor ovozsiz.
- `guts-2-kun-subtitr.srt` — 20 ta subtitr satri.
- `out/guts-2-kun-ovozli.mp4` — diktor ovozi qo'shilgan tayyor video (Actions yaratadi).
- `PROMPTS.md` — rasm/video/ovoz uchun proptlar.
- `src/` — videoni qayta yasash kodi: `build.py` (sahnalar), `audio.py` (fon ovozi), `cut/` (qahramon kesilmalari).

## Qayta yasash
```
cd src
python3 build.py srt ../guts-2-kun-subtitr.srt
python3 build.py scene 0,1,2,3,4,5,6,7,8,9
python3 audio.py bed.wav
```
(`chunks/` papkasidagi sahnalarni ffmpeg `concat` bilan birlashtirib, `bed.wav` ni qo'shing.)

Ovozni qo'shish: Actions → "Guts 2-kun ovoz qo'shish" → Run workflow.
