import glob, json, numpy as np
from faster_whisper import WhisperModel
m=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=4)
out={}
for f in sorted(glob.glob('references/*.mp4'))+sorted(glob.glob('rea-videos/*.mp4')):
    segs,info=m.transcribe(f,word_timestamps=True,vad_filter=True)
    words=[w for s in segs for w in s.words]
    if not words: out[f]=dict(lang=info.language,words=0); print(f,'no speech'); continue
    gaps=[words[i+1].start-words[i].end for i in range(len(words)-1)]
    span=words[-1].end-words[0].start
    r=dict(lang=info.language,p=round(info.language_probability,2),words=len(words),first_word_at=round(words[0].start,2),wps=round(len(words)/span,2),gaps_over_0_3s=sum(g>0.3 for g in gaps),max_gap=round(max(gaps) if gaps else 0,2),text=' '.join(w.word.strip() for w in words))
    out[f]=r; print(f, {k:v for k,v in r.items() if k!='text'})
json.dump(out,open('references/analysis/speech.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
