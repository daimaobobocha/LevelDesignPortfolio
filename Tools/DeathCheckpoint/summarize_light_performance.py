import csv,json,statistics,sys
from pathlib import Path
folder=Path(sys.argv[1]);groups={}
metrics=['GPUTime','GPU/ShadowDepths','GPU/ShadowProjection','GPU/Lights','FrameTime','GameThreadTime','RenderThreadTime','GPUMem/LocalUsedMB']
for path in folder.glob('*.csv'):
    view=path.stem.split('_')[0];mode=path.stem.split('_')[-1]
    bucket=groups.setdefault((view,mode),{k:[] for k in metrics})
    with path.open() as f:
        for row in list(csv.DictReader(f))[10:-10]:
            for k in metrics:
                try:bucket[k].append(float(row[k]))
                except (ValueError,KeyError,TypeError):pass
result=[]
for (view,mode),bucket in groups.items():
    result.append({'view':view,'mode':mode,'frames':len(bucket['GPUTime']),**{k:round(statistics.median(v),4) for k,v in bucket.items() if v}})
(folder/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
