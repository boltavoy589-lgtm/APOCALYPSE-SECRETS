import json, subprocess
sc = json.load(open('script.json', encoding='utf-8'))
meta = {m['n']: m for m in json.load(open('voice/words.json', encoding='utf-8'))}
GAP = 0.18
AFTER = {('hook', 1): 0.55, ('hook', 3): 0.2, ('stairs', 3): 1.6, ('trap', 1): 0.7, ('trap', 3): 0.35, ('trap', 4): 0.3}
LEAD = {'hook': 1.7}
TAIL = {'end': 3.2}
t = 0.0; n = 0; scenes = []
for s in sc['scenes']:
    start = t; t += LEAD.get(s['id'], 0.35)
    cues = []
    for i, c in enumerate(s['cues']):
        n += 1; m = meta[n]
        wend = m['words'][-1]['t'] + m['words'][-1]['d']
        dur = wend + 0.22
        cues.append(dict(n=n, text=c['text'], voice=c.get('voice', sc['voice']), start=round(t, 3), dur=round(dur, 3), end=round(t + dur, 3), words=m['words']))
        t += dur + AFTER.get((s['id'], i), GAP)
    t += TAIL.get(s['id'], 0.3)
    scenes.append(dict(id=s['id'], tag=s['tag'], sub=s['sub'], start=round(start, 3), end=round(t, 3), cues=cues))
json.dump(dict(total=round(t, 3), scenes=scenes), open('web/timeline.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('total', round(t, 1), [(x['id'], round(x['end'] - x['start'], 1)) for x in scenes])
