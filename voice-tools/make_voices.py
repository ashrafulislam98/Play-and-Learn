"""Makes the voice files for Play and Learn.
Put this file, phrases.json (and phrases.csv) in the SAME folder as index.html, then run:
    pip install edge-tts
    python make_voices.py
It creates an 'audio' folder. Upload that folder to GitHub with the other files.
Files that already exist (for example your own recordings) are never replaced."""
import asyncio, json, os, sys, argparse
try:
    import edge_tts
except ImportError:
    edge_tts = None
VOICES = {"en": "en-US-AnaNeural", "bn": "bn-BD-NabanitaNeural", "ar": "ar-SA-ZariyahNeural"}
ap = argparse.ArgumentParser()
ap.add_argument("--rate", default="-25%", help="speed, e.g. -25%% is slower")
ap.add_argument("--only", help="en, bn or ar")
for l in VOICES: ap.add_argument("--%s-voice" % l, help="voice name for %s" % l)
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(here, "phrases.json"), encoding="utf-8"))
out = os.path.join(here, "audio")
def ok(p): return os.path.exists(p) and os.path.getsize(p) > 500
missing = 0
async def one(sem, lang, it, voice):
    global missing
    path = os.path.join(out, lang, it["file"])
    if ok(path): return
    if edge_tts is None: missing += 1; return
    async with sem:
        err = None
        for _ in range(3):
            try:
                await edge_tts.Communicate(it["text"], voice, rate=a.rate).save(path); return
            except Exception as e:
                err = e; await asyncio.sleep(2)
        missing += 1; print("FAILED:", lang, it["text"], err)
async def main():
    sem = asyncio.Semaphore(4); jobs = []
    for lang, items in P.items():
        if a.only and a.only != lang: continue
        os.makedirs(os.path.join(out, lang), exist_ok=True)
        voice = getattr(a, lang + "_voice") or VOICES[lang]
        jobs += [one(sem, lang, it, voice) for it in items]
    await asyncio.gather(*jobs)
asyncio.run(main())
idx = {l: {it["key"]: it["file"] for it in items if ok(os.path.join(out, l, it["file"]))} for l, items in P.items()}
os.makedirs(out, exist_ok=True)
json.dump(idx, open(os.path.join(out, "index.json"), "w", encoding="utf-8"), ensure_ascii=False)
print({l: len(v) for l, v in idx.items()}, "files ready;", missing, "missing")
if edge_tts is None and missing: print("Missing files. Install the tool first:  pip install edge-tts")
