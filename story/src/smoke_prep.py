import json, math
from shapely.geometry import shape
D='/mnt/user-data/uploads/projects/two-rivers/data/processed/'
st=json.load(open(D+'smoke_2018_stations.json')); g=json.load(open(D+'smoke_plumes_2018.geojson'))
LON0,LAT1,K=-124.6,54.4,0.616; W=240
sx=W/((7.0)*K)
def P(lon,lat): return ((lon-LON0)*K*sx, (LAT1-lat)*sx)
H=round(5.5*sx,1)
i0=st['dates'].index('2018-07-01'); i1=st['dates'].index('2018-09-30')
dates=st['dates'][i0:i1+1]
stations=[{"name":s['name'],"xy":[round(v,1) for v in P(s['lon'],s['lat'])],"v":st['values'][s['name']][i0:i1+1]} for s in st['stations']]
plumes={}
for f in g['features']:
    d=f['properties']['date']; den=f['properties']['density']
    geom=shape(f['geometry']).simplify(0.03)
    polys=getattr(geom,'geoms',[geom]); out=""
    for p in polys:
        if p.is_empty or p.geom_type!='Polygon': continue
        out+="M"+" L".join("%.1f %.1f"%P(x,y) for x,y in p.exterior.coords)+"Z"
    if out: plumes.setdefault(d,[]).append([den,out])
# simplified river line through towns (schematic)
FR=[(-118.4,52.6),(-119.3,52.83),(-120.2,53.3),(-121.5,53.95),(-122.75,53.92),(-122.49,52.98),(-122.28,52.35),(-122.15,51.7),(-121.94,50.69),(-121.58,50.23),(-121.44,49.38),(-121.8,49.2),(-122.3,49.13),(-122.9,49.2),(-123.18,49.12)]
TH=[(-121.58,50.23),(-121.28,50.72),(-120.33,50.67)]
line=lambda L:"M"+" L".join("%.1f %.1f"%P(*p) for p in L)
labels=[["Prince George",*[round(v,1) for v in P(-122.75,53.92)]],["Kamloops",*[round(v,1) for v in P(-120.33,50.67)]]]
from shapely.geometry import Point
pmst=[x for x in st['stations'] if x['name'].startswith('Port Moody')][0]
pt=Point(pmst['lon'],pmst['lat']); RANK={'Light':1,'Medium':2,'Heavy':3}
over={}
for f in g['features']:
    if shape(f['geometry']).contains(pt):
        d=f['properties']['date']; over[d]=max(over.get(d,0),RANK.get(f['properties']['density'],1))
overhead=[over.get(d,0) for d in dates]
out={"overhead":overhead,"labels":labels,"dates":dates,"stations":stations,"plumes":plumes,"fraser":line(FR),"thompson":line(TH),"w":W,"h":H}
json.dump(out,open('/root/scroll/smoke.json','w'),separators=(',',':'))
import os; print(len(dates), os.path.getsize('/root/scroll/smoke.json'), H)
pm=[s for s in stations if s['name'].startswith('Port Moody')][0]['v']; print(max(x for x in pm if x is not None), dates[pm.index(max(x for x in pm if x is not None))])
