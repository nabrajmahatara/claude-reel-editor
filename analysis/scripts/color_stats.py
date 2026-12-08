import sys, av, numpy as np, json
rows=[]
crops={}
for line in open('references/analysis/crops.txt'):
    n,f,c=line.strip().split('|'); w,h,x,y=map(int,c.split(':')); crops[f]=(x,y,w,h)
import glob
files=sorted(glob.glob('references/*.mp4'))+sorted(glob.glob('rea-videos/*.mp4'))
for f in files:
    c=crops.get(f)
    ct=av.open(f); s=ct.streams.video[0]; fps=float(s.average_rate); step=max(1,int(round(fps)))
    acc=[]
    for i,fr in enumerate(ct.decode(s)):
        if i%step: continue
        a=fr.to_ndarray(format='rgb24').astype(np.float32)/255
        if c: x,y,w,h=c; a=a[y:y+h,x:x+w]
        else:
            H,W,_=a.shape; a=a[int(H*.05):int(H*.95),int(W*.05):int(W*.95)]
        acc.append(a[::4,::4].reshape(-1,3))
    p=np.concatenate(acc); Y=p@np.array([.2126,.7152,.0722])
    mx=p.max(1); mn=p.min(1); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-6),0)
    def tint(m):
        q=p[m].mean(0); return [round(float(v)*255) for v in q] if m.sum() else None
    sh=Y<np.percentile(Y,15); hi=Y>np.percentile(Y,85); mid=(~sh)&(~hi)
    r=dict(video=f.split('/')[-1][:40],Ymean=round(float(Y.mean()),3),p5=round(float(np.percentile(Y,5)),3),p95=round(float(np.percentile(Y,95)),3),contrast_std=round(float(Y.std()),3),sat=round(float(sat.mean()),3),shadowRGB=tint(sh),midRGB=tint(mid),highRGB=tint(hi),warmth_RminusB_mid=round(float((p[mid,0]-p[mid,2]).mean())*255,1))
    rows.append(r); print(json.dumps(r))
json.dump(rows,open('references/analysis/color_stats.json','w'),indent=1)
