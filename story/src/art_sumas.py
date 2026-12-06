import json, math, random
random.seed(7)
INK="#111111"; PAPER="#F3EEE3"; COBALT="#2340FF"; TOMATO="#FF5A36"; SUN="#FFD23F"; KELP="#00B386"; LILAC="#B9A4FF"; PINK="#FF6FB0"; WHITE="#FFFFFF"
S=f'stroke="{INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"'
S3=f'stroke="{INK}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'
flood=json.load(open('/mnt/user-data/uploads/projects/two-rivers/data/processed/flood_2021.json'))
days=[{"d":r["date"],"lvl":r["sumas_level_m"],"nk":r["nooksack_flow_m3s"]} for r in flood["days"]]

def scallop_bottom(y, x0=-40, x1=1640, w=110, h=34, jitter=10):
    p=f"M{x0} -40 L{x1} -40 L{x1} {y}"
    x=x1
    while x> x0:
        nx=x-w; yy=y+random.randint(-jitter,jitter)
        p+=f" Q{x-w/2} {yy+h} {nx} {yy}"
        x=nx
    return p+" Z"

def wave(x0,x1,period,amp,y=0):
    p=f"M{x0} {y}"
    x=x0
    while x<x1:
        p+=f" q{period/4} {-amp} {period/2} 0 t{period/2} 0"
        x+=period
    return p

parts=[]
A=parts.append
A(f'''<defs>
<pattern id="dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="1.6" fill="{INK}"/></pattern>
<pattern id="dotsP" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.8" fill="{PAPER}"/><circle cx="9" cy="9" r="1.8" fill="{PAPER}"/></pattern>
</defs>''')
# sky
A(f'<rect x="-40" y="-40" width="1680" height="980" fill="{PAPER}"/>')
# far mountains: Cascades with Mt Baker-ish peak, and Sumas Mountain on the left
A(f'<g id="far">')
A(f'<path d="M640 610 L820 500 L930 540 L1060 450 L1180 330 L1300 450 L1420 410 L1520 470 L1660 430 L1660 610 Z" fill="{LILAC}" {S}/>')
A(f'<path d="M1180 330 L1060 450 L1120 610 L1150 470 Z" fill="url(#dots)" opacity="0.45"/>')
A(f'<path d="M1180 330 L1222 372 L1204 366 L1190 384 L1174 368 L1156 380 L1146 364 Z" fill="{WHITE}" {S3}/>')
A(f'<path d="M-40 610 L60 470 L190 390 L310 380 L430 440 L560 520 L700 610 Z" fill="{KELP}" {S}/>')
A(f'<path d="M190 390 L60 470 L-40 610 L170 610 L230 470 Z" fill="url(#dots)" opacity="0.45"/>')
A('</g>')
A(f'<g id="sun" style="opacity:0"><circle cx="1420" cy="150" r="58" fill="{SUN}" {S}/>'+"".join(f'<line x1="{1420+78*math.cos(a):.0f}" y1="{150+78*math.sin(a):.0f}" x2="{1420+104*math.cos(a):.0f}" y2="{150+104*math.sin(a):.0f}" {S}/>' for a in [i*math.pi/6 for i in range(12)])+'</g>')
# clouds (atmospheric river)
A(f'<g id="clouds"><path d="{scallop_bottom(150)}" fill="{LILAC}" {S}/>')
A(f'<path d="{scallop_bottom(150)}" fill="url(#dots)" opacity="0.35" transform="translate(0,-28)"/>')
A(f'<path d="{scallop_bottom(70,w=140,h=40)}" fill="{COBALT}" {S}/></g>')
# rain
rain=[]
for i in range(150):
    x=random.uniform(-40,1640); y=random.uniform(180,560); L=random.uniform(18,30)
    rain.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-L*0.35:.0f}" y2="{y+L:.0f}"/>')
A(f'<g id="rain" stroke="{COBALT}" stroke-width="3" stroke-linecap="round">'+"".join(rain)+'</g>')
# fields
A('<g id="fields">')
rows=[(600,628,[SUN,KELP,SUN,KELP,PAPER,KELP,SUN,KELP]),(628,662,[KELP,SUN,PAPER,KELP,SUN,KELP,SUN]),(662,704,[SUN,KELP,SUN,PAPER,KELP,SUN])]
for (y0,y1,cols) in rows:
    n=len(cols); w=1680/n; sk=18
    for i,c in enumerate(cols):
        x0=-40+i*w
        A(f'<path d="M{x0:.0f} {y0} L{x0+w:.0f} {y0} L{x0+w-sk:.0f} {y1} L{x0-sk:.0f} {y1} Z" fill="{c}" {S3}/>')
        if c==KELP and i%2==0:
            A(f'<path d="M{x0:.0f} {y0} L{x0+w:.0f} {y0} L{x0+w-sk:.0f} {y1} L{x0-sk:.0f} {y1} Z" fill="url(#dots)" opacity="0.3"/>')
A('</g>')

# tulip fields: bare planted rows in November, blooms in spring
def para(x0,x1,y0,y1,sk=18): return f"M{x0} {y0} L{x1} {y0} L{x1-sk} {y1} L{x0-sk} {y1} Z"
TF=[(-40,520,662,704),(1290,1660,628,662)]
A('<g id="tulip-soil">')
for (x0,x1,y0,y1) in TF:
    A(f'<path d="{para(x0,x1,y0,y1)}" fill="#C9A57A" {S3}/>')
    nrow=3 if y1-y0>36 else 2
    for r in range(nrow):
        yy=y0+(r+0.7)*(y1-y0)/nrow
        A(f'<line x1="{x0+4}" y1="{yy:.0f}" x2="{x1-22}" y2="{yy:.0f}" stroke="#7A5C43" stroke-width="3" stroke-dasharray="10 6"/>')
A('</g>')
TCOL=[TOMATO,PINK,SUN,LILAC,WHITE]
A('<g id="tulips" style="opacity:0">')
for fi,(x0,x1,y0,y1) in enumerate(TF):
    nrow=4 if y1-y0>36 else 3
    for r in range(nrow):
        yy=y0+(r+0.7)*(y1-y0)/nrow
        c=TCOL[(r+fi*2)%len(TCOL)]
        x=x0+8
        while x<x1-26:
            A(f'<path d="M{x:.0f} {yy+6:.0f} v-8" stroke="{INK}" stroke-width="3"/><path d="M{x-8:.0f} {yy-14:.0f} l4 6 l4 -6 l4 6 l4 -6 v8 a8 8 0 0 1 -16 0 Z" fill="{c}" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>')
            x+=26
A('</g>')

# power poles and wires
A('<g id="poles">')
px=[90,330,570,810,1350,1590]
for x in px:
    A(f'<line x1="{x}" y1="604" x2="{x}" y2="520" {S}/><line x1="{x-16}" y1="532" x2="{x+16}" y2="532" {S3}/>')
for a,b in zip(px,px[1:]):
    A(f'<path d="M{a} 532 Q{(a+b)/2} 552 {b} 532" fill="none" stroke="{INK}" stroke-width="2"/>')
A('</g>')
# trees
def tree(x,y,r,c=KELP):
    return (f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y-r*1.2}" {S}/>'
            f'<ellipse cx="{x}" cy="{y-r*1.9}" rx="{r*0.75}" ry="{r*1.25}" fill="{c}" {S}/>'
            f'<ellipse cx="{x+r*0.25}" cy="{y-r*1.7}" rx="{r*0.4}" ry="{r*0.85}" fill="url(#dots)" opacity="0.4"/>')
A('<g id="trees">'+tree(1300,612,30)+tree(1350,610,36)+tree(1400,612,28)+tree(880,612,26)+'</g>')
# barn, silo, house
A('<g id="farm">')
A(f'<path d="M960 690 L960 600 L1040 548 L1120 600 L1120 690 Z" fill="{TOMATO}" {S}/>')
A(f'<path d="M948 604 L1040 540 L1132 604" fill="none" stroke="{INK}" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>')
A(f'<rect x="1012" y="630" width="56" height="60" fill="{WHITE}" {S3}/><path d="M1012 630 L1068 690 M1068 630 L1012 690" {S3}/>')
A(f'<rect x="1030" y="578" width="20" height="18" fill="{WHITE}" {S3}/>')
A(f'<path d="M1120 690 L1120 600 L1040 548 L1100 600 L1100 690 Z" fill="url(#dots)" opacity="0.35"/>')
A(f'<rect x="1138" y="560" width="44" height="130" fill="{PAPER}" {S}/><path d="M1138 560 Q1160 528 1182 560" fill="{COBALT}" {S}/>')
for yy in range(585,690,25): A(f'<line x1="1138" y1="{yy}" x2="1182" y2="{yy}" stroke="{INK}" stroke-width="2"/>')
A(f'<rect x="1190" y="640" width="70" height="50" fill="{SUN}" {S}/><path d="M1182 642 L1225 610 L1268 642 Z" fill="{PINK}" {S}/><rect x="1212" y="655" width="18" height="18" fill="{WHITE}" {S3}/>')
A('</g>')
# dyke with gravel path, and a parked gravel bike
A('<g id="dyke">')
A(f'<path d="M-40 704 L1640 704 L1640 726 L-40 726 Z" fill="{PAPER}" {S3}/>')
A(f'<path d="M-40 708 L1640 708 L1640 722 L-40 722 Z" fill="url(#dots)" opacity="0.22"/>')
A(f'<path d="M-40 726 L1640 726 L1640 812 L-40 812 Z" fill="{KELP}" {S3}/>')
A(f'<path d="M-40 760 L1640 760 L1640 812 L-40 812 Z" fill="url(#dots)" opacity="0.35"/>')
# bike at x~470, wheels on path y~704
bx,by=470,718
A(f'<g id="bike" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">'
  f'<circle cx="{bx}" cy="{by-18}" r="18" fill="{PAPER}"/><circle cx="{bx+64}" cy="{by-18}" r="18" fill="{PAPER}"/>'
  f'<path d="M{bx} {by-18} L{bx+24} {by-52} L{bx+54} {by-50} L{bx+64} {by-18} M{bx+24} {by-52} L{bx+30} {by-18} L{bx} {by-18} M{bx+30} {by-18} L{bx+54} {by-50}" stroke="{TOMATO}" stroke-width="5"/>'
  f'<path d="M{bx+20} {by-60} L{bx+32} {by-60} M{bx+54} {by-50} L{bx+52} {by-62} Q{bx+62} {by-66} {bx+64} {by-58}"/>'
  '</g>')
A('</g>')
# water (moves up and down)
wv=wave(-40,1680,80,7)
A(f'<g id="water" style="transform:translateY(795px)">'
  f'<path d="{wv} L1680 300 L-40 300 Z" fill="{COBALT}" {S}/>'
  f'<path d="{wv} L1680 300 L-40 300 Z" fill="url(#dotsP)" opacity="0.35"/>'
  f'<path d="{wave(-20,1680,120,5,22)}" fill="none" stroke="{PAPER}" stroke-width="3" stroke-dasharray="40 50"/>'
  f'<path d="{wave(10,1680,140,5,48)}" fill="none" stroke="{PAPER}" stroke-width="3" stroke-dasharray="30 70"/>'
  '</g>')
# staff gauge in the river
gx=760
A('<g id="gauge">')
A(f'<rect x="{gx}" y="560" width="34" height="330" fill="{WHITE}" {S}/>')
for i,yy in enumerate(range(572,880,22)):
    A(f'<path d="M{gx+4} {yy} h22 v6 h-12 v4 h12 v6 h-22 Z" fill="{COBALT if i%2 else INK}"/>')
A(f'<rect x="{gx-6}" y="548" width="46" height="14" fill="{TOMATO}" {S3}/>')
A('</g>')
# near bank with grass tufts and fence
A('<g id="near">')
A(f'<path d="M-40 900 L-40 862 Q200 846 420 858 Q700 872 980 856 Q1300 842 1640 860 L1640 940 L-40 940 Z" fill="{KELP}" {S}/>')
A(f'<path d="M-40 900 L-40 880 Q400 870 800 884 Q1200 896 1640 878 L1640 940 L-40 940 Z" fill="url(#dots)" opacity="0.4"/>')
for x in range(-20,1640,46):
    h=random.randint(10,22); y=858+random.randint(-4,6)
    A(f'<path d="M{x} {y} l-6 {-h} M{x+6} {y} l2 {-h-6} M{x+12} {y} l8 {-h}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
for x in [1240,1330,1420,1510,1600]:
    A(f'<rect x="{x}" y="806" width="14" height="60" fill="{SUN}" {S3}/>')
A(f'<path d="M1240 822 L1614 822 M1240 842 L1614 842" stroke="{INK}" stroke-width="3"/>')
A('</g>')

svg=('<svg id="scene" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" role="img" '
     'aria-labelledby="scene-title"><title id="scene-title">Illustration of Sumas Prairie farmland during the November 2021 flood: '
     'a red barn, tulip fields, and other fields beside a dyke, mountains behind, with river water that rises and falls with the gauge readings.</title>'
     + "".join(parts) + '</svg>')

html=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Art test: Sumas Prairie, November 2021</title>
<link rel="stylesheet" href="https://fonts.bunny.net/css?family=bricolage-grotesque:400,700,800|space-mono:400,700&display=swap">
<style>
:root{{--ink:{INK};--paper:{PAPER};--cobalt:{COBALT};}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Bricolage Grotesque",system-ui,sans-serif;}}
main{{max-width:1240px;margin:0 auto;padding:24px 16px 48px}}
h1{{font-weight:800;font-size:clamp(1.6rem,4vw,2.4rem);margin:0 0 4px}}
.eyebrow{{font-family:"Space Mono",monospace;font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;background:#fff;border:2px solid var(--ink);display:inline-block;padding:2px 8px;margin-bottom:12px}}
.stage{{position:relative;aspect-ratio:16/9;border:3px solid var(--ink);box-shadow:8px 8px 0 var(--ink);background:var(--paper);overflow:hidden}}
.stage svg{{position:absolute;inset:0;width:100%;height:100%;display:block}}
#water{{transition:transform .35s ease-out}}
#rain,#clouds,#sun,#tulips{{transition:opacity .5s ease-out}}
@media (max-width:640px){{.stage{{aspect-ratio:auto;height:380px}}.readout{{min-height:7.5em}}}}
@media (prefers-reduced-motion: reduce){{#water,#rain,#clouds,#sun,#tulips{{transition:none}}}}
.controls{{margin-top:22px;border:2px solid var(--ink);background:#fff;padding:14px 16px;box-shadow:4px 4px 0 var(--ink)}}
.controls label{{font-weight:700;display:block;margin-bottom:6px}}
input[type=range]{{width:100%;accent-color:var(--cobalt);height:28px}}
input[type=range]:focus-visible{{outline:3px solid var(--cobalt);outline-offset:3px}}
.readout{{font-family:"Space Mono",monospace;font-size:.95rem;margin-top:8px;min-height:3.2em}}
.note{{font-family:"Space Mono",monospace;font-size:.78rem;color:#5A544A;margin-top:14px;line-height:1.5}}
</style></head><body><main>
<span class="eyebrow">Art test · not part of the site yet</span>
<h1>Sumas Prairie, November 2021</h1>
<div class="stage">{svg}</div>
<div class="controls">
<label for="day">Drag through the days, then one more step for spring (or use the arrow keys)</label>
<input id="day" type="range" min="0" max="{len(days)}" value="0" step="1">
<div class="readout" id="readout" aria-live="polite"></div>
</div>
<p class="note">Water height follows the daily Sumas River level at Huntingdon (Water Survey of Canada, HYDAT, Open Government Licence - Canada). Rain follows the Nooksack River flow at North Cedarville, WA (US Geological Survey, public domain). Illustrative: the drawing is not to scale. Tulip festival: Country Life in BC, 19 April 2023.</p>
</main>
<script>
const DAYS={json.dumps(days)};
const water=document.getElementById("water"), rain=document.getElementById("rain");
const clouds=document.getElementById("clouds"), sun=document.getElementById("sun"), tulips=document.getElementById("tulips");
const slider=document.getElementById("day"), out=document.getElementById("readout");
// Level (m) to the top of the water on the drawing (y), point by point
const STOPS=[[1.8,795],[2.6,772],[3.0,722],[3.4,690],[4.11,645]];
function yFor(l){{ if(l==null) return null;
  if(l<=STOPS[0][0]) return STOPS[0][1];
  for(let i=1;i<STOPS.length;i++){{ const [a,ya]=STOPS[i-1],[b,yb]=STOPS[i];
    if(l<=b) return ya+(yb-ya)*(l-a)/(b-a); }}
  return STOPS[STOPS.length-1][1]; }}
const fmt=new Intl.DateTimeFormat("en-CA",{{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"}});
function show(i){{
  const spring = i>=DAYS.length;
  clouds.style.opacity = spring?0:1; sun.style.opacity = spring?1:0; tulips.style.opacity = spring?1:0;
  if(spring){{ water.style.transform="translateY(795px)"; rain.style.opacity=0;
    out.textContent="Spring 2023 · The Abbotsford Tulip Festival returned to Sumas Prairie, on a flower farm that was flooded in 2021."; return; }}
  const d=DAYS[i]; const y=yFor(d.lvl);
  if(y!=null) water.style.transform="translateY("+y.toFixed(1)+"px)";
  rain.style.opacity=Math.min(1,0.08+d.nk/1400).toFixed(2);
  out.textContent=fmt.format(new Date(d.d+"T00:00:00Z"))+" · Sumas River "+(d.lvl==null?"no reading":d.lvl.toFixed(2)+" m")+" · Nooksack "+Math.round(d.nk).toLocaleString("en-CA")+" m³/s";
}}
slider.addEventListener("input",()=>show(+slider.value));
show(0);
</script></body></html>'''
open('/root/art/art-test.html','w').write(html)
print(len(html))
