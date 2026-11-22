#!/usr/bin/env python3
"""script.json -> voice/cueNN.mp3 + voice/words.json (so'z vaqtlari bilan). Edge TTS, zaxirada gTTS."""
import asyncio, json, os, sys

def cues(script):
    n = 0
    for sc in script["scenes"]:
        for c in sc["cues"]:
            n += 1
            yield n, sc["id"], c

async def edge_cue(text, voice, out, rate, pitch):
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words, audio = [], bytearray()
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7, "w": ch["text"]})
    if len(audio) < 500:
        raise RuntimeError("bo'sh audio")
    open(out, "wb").write(audio)
    return words

def gtts_cue(text, out):
    from gtts import gTTS
    gTTS(text=text, lang="uz").save(out)
    ws = text.split()
    return [{"t": i * 0.4, "d": 0.4, "w": w} for i, w in enumerate(ws)]

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    script = json.load(open(os.path.join(here, "script.json"), encoding="utf-8"))
    os.makedirs(os.path.join(here, "voice"), exist_ok=True)
    meta = []
    for n, sid, c in cues(script):
        out = os.path.join(here, "voice", f"cue{n:02d}.mp3")
        voice = c.get("voice", script["voice"])
        rate = os.environ.get("UZ_RATE", "+4%")
        pitch = "-2Hz" if "Sardor" in voice else "+0Hz"
        engine = "edge"
        try:
            words = asyncio.run(edge_cue(c["text"], voice, out, rate, pitch))
        except Exception as e:
            print(f"cue{n:02d}: edge ishlamadi ({e}), gTTS", file=sys.stderr)
            words = gtts_cue(c["text"], out); engine = "gtts"
        meta.append({"n": n, "scene": sid, "text": c["text"], "voice": voice, "engine": engine, "words": words})
        print(f"[{n:02d}] {engine} {len(words)} so'z  {c['text'][:48]}", flush=True)
    json.dump(meta, open(os.path.join(here, "voice", "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
    # ovoz matni (nusxalash uchun)
    with open(os.path.join(here, "ovoz-matni.txt"), "w", encoding="utf-8") as f:
        for m in meta: f.write(m["text"] + "\n")

if __name__ == "__main__":
    main()
