import math, random
random.seed(11)
INK="#111111"; PAPER="#F3EEE3"; COBALT="#2340FF"; TOMATO="#FF5A36"; SUN="#FFD23F"; KELP="#00B386"; LILAC="#B9A4FF"; PINK="#FF6FB0"; WHITE="#FFFFFF"; STONE="#C9C1B3"
FR2="#FF2E97"; FRL="#FF5CB8"; FR="#C4006A"; ED2="#FFC800"; EDL="#FFD23F"; ED="#7D5A00"
S=f'stroke="{INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"'
S3=f'stroke="{INK}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'
def defs(p): return f'''<defs><pattern id="{p}dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="1.6" fill="{INK}"/></pattern>
<pattern id="{p}dotsW" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1.4" fill="{LILAC}"/></pattern></defs>'''
def catmull(pts, n=14):
    out=[]; P=[pts[0]]+pts+[pts[-1]]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        for k in range(n):
            t=k/n; t2=t*t; t3=t2*t
            out.append(tuple(0.5*((2*p1[j])+(-p0[j]+p2[j])*t+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t2+(-p0[j]+3*p1[j]-3*p2[j]+p3[j])*t3) for j in (0,1)))
    out.append(pts[-1]); return out
def ribbon(pts,w0,w1):
    c=catmull(pts); L=[];R=[]
    for i,(x,y) in enumerate(c):
        a=c[max(i-1,0)]; b=c[min(i+1,len(c)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
        nx,ny=-dy/d,dx/d; t=i/(len(c)-1); w=w0+(w1-w0)*t**1.3
        L.append((x+nx*w,y+ny*w)); R.append((x-nx*w,y-ny*w))
    return "M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in L+R[::-1])+" Z", c
def snowcap(px,py,lx,rx,depth):
    # zigzag snow cap below a peak (px,py), left slope point (lx), right (rx) at y=py+depth
    pts=[(px,py)]
    yb=py+depth
    pts.append((px+(rx-px)*depth/ (abs(rx-px) or 1)*0+ (rx-px)*0.0, py))
    xs=[lx+(rx-lx)*k/5 for k in range(6)]
    poly=f"M{px} {py} L{rx:.0f} {yb:.0f}"
    for k,x in enumerate(reversed(xs[1:-1])):
        poly+=f" L{x:.0f} {yb-(14 if k%2==0 else -6):.0f}"
    poly+=f" L{lx:.0f} {yb:.0f} Z"
    return poly
def conifer(x,y,h,c=KELP):
    w=h*0.42
    return (f'<path d="M{x} {y-h} L{x+w*0.55:.0f} {y-h*0.55:.0f} L{x+w*0.3:.0f} {y-h*0.55:.0f} L{x+w:.0f} {y-h*0.1:.0f} L{x-w:.0f} {y-h*0.1:.0f} L{x-w*0.3:.0f} {y-h*0.55:.0f} L{x-w*0.55:.0f} {y-h*0.55:.0f} Z" fill="{c}" {S3}/>'
            f'<line x1="{x}" y1="{y-h*0.1:.0f}" x2="{x}" y2="{y}" {S3}/>')

# ---------------- FRASER SOURCE ----------------
F=[defs("f")]
A=F.append
A(f'<rect x="-40" y="-40" width="1680" height="980" fill="{PAPER}"/>')
A(f'<g><circle cx="1210" cy="130" r="50" fill="{SUN}" {S}/>'+"".join(f'<line x1="{1210+68*math.cos(a):.0f}" y1="{130+68*math.sin(a):.0f}" x2="{1210+90*math.cos(a):.0f}" y2="{130+90*math.sin(a):.0f}" {S}/>' for a in [i*math.pi/6 for i in range(12)])+'</g>')
PEAKS=[(140,500,-80,330),(420,450,240,600),(1200,300,1040,1380),(1470,380,1330,1660),(880,150,640,1120)]
for px,py,lx,rx in PEAKS:
    A(f'<path d="M{lx} 720 L{px} {py} L{rx} 720 Z" fill="{LILAC}" {S}/>')
    A(f'<path d="M{px} {py} L{lx} 720 L{px-30} 720 Z" fill="url(#fdots)" opacity="0.4"/>')
    dp=int((720-py)*0.22); fl=(px-lx)/(720-py); fr=(rx-px)/(720-py)
    x1=px-fl*dp; x2=px+fr*dp
    A(f'<path d="M{px} {py} L{x2:.0f} {py+dp} L{(px+x2)/2:.0f} {py+dp-14:.0f} L{px} {py+dp+8} L{(px+x1)/2:.0f} {py+dp-12:.0f} L{x1:.0f} {py+dp} Z" fill="{WHITE}" {S3}/>')
# glacier: one white body that flows out of the big peak's snow cap, with jagged edges and no line where they meet
GL=[(850,236),(838,280),(846,320),(830,360),(838,400),(818,440),(826,480),(806,522)]
GR=[(910,236),(902,284),(914,326),(892,370),(900,410),(874,450),(878,490),(850,526)]
body="M"+" L".join(f"{x} {y}" for x,y in GL)+" L"+" L".join(f"{x} {y}" for x,y in reversed(GR))+" Z"
A(f'<path d="{body}" fill="{WHITE}"/>')
A('<path d="M'+" L".join(f"{x} {y}" for x,y in GL[1:])+f'" fill="none" {S3}/>')
A('<path d="M'+" L".join(f"{x} {y}" for x,y in GR[1:])+f'" fill="none" {S3}/>')
A(f'<path d="M806 522 L850 526" {S3}/>')
for (x,y) in [(858,300),(866,340),(850,390),(842,440),(836,486)]:
    A(f'<path d="M{x} {y} l20 -5" stroke="{COBALT}" stroke-width="3" stroke-linecap="round"/>')
# upper snowfield above the treeline, with ski tracks and skis
A(f'<path d="M-40 650 Q300 600 600 660 Q900 700 1200 640 Q1450 605 1640 645 L1640 820 L-40 820 Z" fill="{WHITE}" {S}/>')
A(f'<path d="M-40 700 Q500 670 900 720 Q1300 740 1640 700 L1640 820 L-40 820 Z" fill="url(#fdotsW)" opacity="0.7"/>')
for off in (0,14):
    A(f'<path d="M{170+off} 650 Q260 680 230 720 Q200 750 300 790" fill="none" stroke="{LILAC}" stroke-width="4" stroke-linecap="round" stroke-dasharray="12 9"/>')
    A(f'<path d="M{1080+off} 660 Q1180 690 1130 730 Q1090 760 1200 800" fill="none" stroke="{LILAC}" stroke-width="4" stroke-linecap="round" stroke-dasharray="12 9"/>')
A(f'<g><rect x="1290" y="612" width="15" height="104" rx="7" fill="{TOMATO}" {S3} transform="rotate(-6 1298 716)"/><rect x="1313" y="614" width="15" height="102" rx="7" fill="{TOMATO}" {S3} transform="rotate(5 1320 716)"/>'
  f'<line x1="1356" y1="620" x2="1348" y2="718" {S3}/><circle cx="1350" cy="704" r="7" fill="none" {S3}/><line x1="1374" y1="624" x2="1380" y2="720" {S3}/><circle cx="1379" cy="706" r="7" fill="none" {S3}/></g>')
# forest below the snow, filling the foreground
A(f'<path d="M-40 790 Q300 740 640 790 Q960 830 1280 770 Q1460 740 1640 770 L1640 940 L-40 940 Z" fill="{KELP}" {S}/>')
A(f'<path d="M-40 850 Q500 820 900 870 Q1300 900 1640 850 L1640 940 L-40 940 Z" fill="url(#fdots)" opacity="0.3"/>')
def ridge_y(x):
    if x<640: return 790-50*math.sin(math.pi*(x+40)/680)
    if x<1280: return 790+40*math.sin(math.pi*(x-640)/640)
    return 770-25*math.sin(math.pi*(x-1280)/720)
trees=[]
for x in range(-20,1660,34):
    if 730<x<900: continue
    trees.append(conifer(x,int(ridge_y(x)+28),random.randint(46,72)))
A("".join(trees))
# the young Fraser from the glacier toe to the bottom of the frame
rib,cl=ribbon([(828,522),(812,580),(776,640),(800,700),(856,760),(824,840),(804,940)],6,46)
A(f'<path d="{rib}" fill="{COBALT}" {S}/>')
# a black bear on the riverbank
bx,by=430,846
A(f'<g transform="translate({bx},{by})">'
  f'<path d="M-70 0 Q-80 -50 -40 -66 Q0 -80 40 -62 Q66 -52 70 -30 L74 0 Z" fill="#2A2A2A" {S}/>'
  f'<rect x="-62" y="-8" width="22" height="34" rx="6" fill="#2A2A2A" {S3}/><rect x="36" y="-8" width="22" height="34" rx="6" fill="#2A2A2A" {S3}/>'
  f'<circle cx="70" cy="-60" r="10" fill="#2A2A2A" {S3}/><circle cx="96" cy="-60" r="10" fill="#2A2A2A" {S3}/>'
  f'<path d="M62 -44 Q84 -74 108 -48 Q118 -36 112 -26 L88 -22 Q66 -24 62 -44 Z" fill="#2A2A2A" {S3}/>'
  f'<path d="M98 -40 Q120 -40 122 -28 Q118 -18 100 -20 Z" fill="#D9B98A" {S3}/>'
  f'<circle cx="121" cy="-29" r="3.4" fill="{INK}"/><circle cx="90" cy="-46" r="3" fill="{PAPER}"/>'
  f'<path d="M-40 -56 Q0 -68 36 -54" fill="none" stroke="{PAPER}" stroke-width="3" stroke-linecap="round" opacity="0.7"/>'
  '</g>')
fraser="".join(F)

# ---------------- EDEN SOURCE ----------------
E=[defs("e")]
A=E.append
A(f'<rect x="-40" y="-40" width="1680" height="980" fill="{PAPER}"/>')
def cloud(x,y,s):
    return f'<path d="M{x} {y} q{-10*s} {-34*s} {26*s} {-34*s} q{12*s} {-30*s} {48*s} {-18*s} q{30*s} {-18*s} {52*s} {10*s} q{34*s} {2*s} {26*s} {42*s} Z" fill="{LILAC}" {S}/>'
A(cloud(160,180,1.3)+cloud(620,140,1.0)+cloud(1180,200,1.4))
# drizzle
for i in range(60):
    x=random.uniform(100,1500); y=random.uniform(200,420)
    A(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-5:.0f}" y2="{y+14:.0f}" stroke="{COBALT}" stroke-width="2.5" stroke-linecap="round" opacity="0.55"/>')
# far fells: Mallerstang Edge (left) and Wild Boar Fell (right, flat top with a steep nose)
A(f'<path d="M-40 700 L-40 560 Q120 420 300 440 Q480 450 620 520 L760 700 Z" fill="{LILAC}" {S}/>')
# Blencathra (Saddleback): Blease Fell, the long summit ridge with its dip, Sharp Edge, and the ridges down its south face
A(f'<path d="M700 700 L760 560 Q800 470 860 430 Q930 360 1000 322 Q1040 318 1060 340 Q1080 370 1100 366 Q1120 346 1148 340 L1168 362 L1180 356 L1192 374 L1206 368 L1220 392 L1260 420 Q1380 470 1460 540 Q1540 600 1640 620 L1640 700 Z" fill="{LILAC}" {S}/>')
# five ridges down the south face (Blease, Gategill, Hall's, Doddick, Scales Fell): short and soft
for (x0,y0,x1,y1) in [(860,430,820,700),(950,350,930,700),(1020,320,1040,700),(1090,368,1150,700),(1148,340,1270,700)]:
    t=0.42; mx,my=x0+(x1-x0)*t, y0+(y1-y0)*t
    A(f'<path d="M{x0} {y0+6} Q{(x0+mx)/2+8:.0f} {(y0+my)/2:.0f} {mx:.0f} {my:.0f}" fill="none" stroke="{INK}" stroke-width="2.5" stroke-linecap="round" opacity="0.75"/>')
    A(f'<path d="M{x0} {y0+6} Q{(x0+mx)/2+8:.0f} {(y0+my)/2:.0f} {mx:.0f} {my:.0f} L{mx-22:.0f} {my:.0f} Q{(x0+mx)/2-8:.0f} {(y0+my)/2:.0f} {x0} {y0+6} Z" fill="url(#edots)" opacity="0.28"/>')
# heather and gorse moorland: a layer above the walled fields, like the snow above the forest
MOOR="M-40 640 Q200 520 470 560 Q700 600 820 640 Q1000 560 1240 540 Q1460 530 1640 600 L1640 800 L-40 800 Z"
A(f'<path d="{MOOR}" fill="{PINK}" {S}/>')
A(f'<path d="M-40 640 Q200 520 470 560 Q300 620 260 800 L-40 800 Z" fill="url(#edots)" opacity="0.3"/>')
def blob(cx,cy,rx,ry,c,seed):
    rnd=random.Random(seed); pts=[]
    for k in range(14):
        a=2*math.pi*k/14; r=1+rnd.uniform(-0.18,0.18)
        pts.append((cx+rx*r*math.cos(a), cy+ry*r*math.sin(a)))
    d="M"+" ".join(f"{x:.0f} {y:.0f}" if i==0 else f"Q{(pts[i-1][0]+x)/2:.0f} {(pts[i-1][1]+y)/2-4:.0f} {x:.0f} {y:.0f}" for i,(x,y) in enumerate(pts))+" Z"
    return f'<path d="{d}" fill="{c}" {S3}/>'
for i,(x,y,rx,ry) in enumerate([(120,600,70,16),(420,595,60,14),(640,625,50,12),(1000,605,70,15),(1300,585,80,16),(1540,610,60,14)]):
    A(blob(x,y,rx,ry,ED2,i))
# walled green fields below the moor
FIELDS="M-40 700 Q200 650 470 672 Q700 694 820 712 Q1000 668 1240 656 Q1460 648 1640 692 L1640 800 L-40 800 Z"
A(f'<path d="{FIELDS}" fill="{KELP}" {S}/>')
A(f'<path d="M-40 700 Q200 650 470 672 Q300 720 260 800 L-40 800 Z" fill="url(#edots)" opacity="0.3"/>')
def wall(d):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{STONE}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="2 7"/>')
A(wall("M-40 700 Q200 650 470 672 Q700 694 820 712 Q1000 668 1240 656 Q1460 648 1640 692"))
A(wall("M300 660 Q312 730 300 800"))
A(wall("M1240 656 Q1228 730 1262 800"))
A(wall("M-40 752 Q300 730 700 776"))
# becks: thin, wiggly, joining the young river
def beck(pts,amp=9,seed=0):
    rnd=random.Random(seed); c=catmull(pts,20); out=[]
    for i,(x,y) in enumerate(c):
        a=c[max(i-1,0)]; b=c[min(i+1,len(c)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
        k=amp*math.sin(i*0.32+seed)*(1-i/len(c)*0.6)
        out.append((x-dy/d*k,y+dx/d*k))
    p="M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in out)
    return (f'<path d="{p}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{p}" fill="none" stroke="{COBALT}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>')
A(beck([(170,575),(260,650),(420,720),(620,770),(800,790)],8,1))
A(beck([(480,580),(530,650),(640,720),(800,790)],7,2))
A(beck([(1180,560),(1080,660),(950,740),(800,790)],8,3))
# foreground meadow
A(f'<path d="M-40 790 Q400 760 800 790 Q1200 820 1640 780 L1640 940 L-40 940 Z" fill="{KELP}" {S}/>')
A(f'<path d="M-40 860 Q500 830 900 870 Q1300 900 1640 850 L1640 940 L-40 940 Z" fill="url(#edots)" opacity="0.35"/>')
rib,cl=ribbon([(800,796),(812,830),(830,860),(806,900),(800,960)],6,34)
A(f'<path d="{rib}" fill="{COBALT}" {S}/>')
A(f'<path d="M812 846 Q822 860 816 876" fill="none" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/>')
for x in range(-20,1640,52):
    y=820+random.randint(-6,10)
    if 760<x<860: continue
    A(f'<path d="M{x} {y} l-6 -16 M{x+6} {y} l2 -20 M{x+12} {y} l8 -16" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
# Swaledale sheep: white fleece, black face, white muzzle, curly horns
def sheep(x,y,s=1.0,flip=False):
    tr=f'transform="translate({x},{y}) scale({-s if flip else s},{s})"'
    return (f'<g {tr}>'
      f'<line x1="-18" y1="10" x2="-18" y2="30" {S3}/><line x1="14" y1="10" x2="14" y2="30" {S3}/>'
      f'<path d="M-34 6 q-6 -18 10 -24 q6 -14 24 -10 q16 -10 30 4 q16 2 12 22 q4 16 -14 18 q-8 10 -26 6 q-18 8 -28 -4 q-14 -2 -8 -12 Z" fill="{WHITE}" {S3}/>'
      f'<path d="M30 -10 q20 -6 26 10 q2 16 -10 22 q-10 2 -16 -8 Z" fill="{INK}"/>'
      f'<ellipse cx="50" cy="16" rx="7" ry="5" fill="{WHITE}"/>'
      f'<path d="M34 -8 q-8 -12 4 -16 q10 0 6 10" fill="none" stroke="{STONE}" stroke-width="5" stroke-linecap="round"/>'
      f'<circle cx="44" cy="2" r="2.2" fill="{WHITE}"/>'
      '</g>')
A(sheep(1300,820,1.2)+sheep(1450,850,1.0,True)+sheep(200,830,1.1,True)+sheep(420,720,0.6)+sheep(1150,720,0.55,True)+sheep(620,860,0.9)+sheep(700,770,0.7,True)+sheep(960,700,0.6))
eden="".join(E)

def svg(id_,body,title):
    return (f'<svg id="{id_}" class="scene" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice" role="img" aria-label="{title}">'+body+'</svg>')
html=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hero test: Source to Sea</title>
<link rel="stylesheet" href="https://fonts.bunny.net/css?family=bricolage-grotesque:400,700,800|space-mono:400,700&display=swap">
<style>
:root{{--ink:{INK};--paper:{PAPER};--river:{FR2};--river-light:{FRL};}}
body[data-river="eden"]{{--river:{ED2};--river-light:{EDL};}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Bricolage Grotesque",system-ui,sans-serif}}
.stage{{position:relative;height:100svh;min-height:560px;overflow:hidden;border-bottom:3px solid var(--ink)}}
.scene{{position:absolute;inset:0;width:100%;height:100%;transition:opacity .45s ease}}
body[data-river="fraser"] #eden-scene, body[data-river="eden"] #fraser-scene{{opacity:0;visibility:hidden}}
@media (prefers-reduced-motion: reduce){{.scene{{transition:none}}}}
.card{{position:absolute;left:clamp(16px,4vw,56px);top:clamp(16px,6vh,64px);width:min(560px,calc(100% - 32px));background:var(--paper);border:3px solid var(--ink);box-shadow:8px 8px 0 var(--ink);padding:20px 22px 18px}}
.eyebrow{{font-family:"Space Mono",monospace;font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;font-weight:700}}
.card h1{{font-weight:800;font-size:clamp(1.9rem,4.6vw,3.2rem);line-height:1.02;margin:8px 0 10px;letter-spacing:-.01em}}
.card h1 .f{{color:{FR}}} .card h1 .e{{color:{ED}}}
.card .lede{{margin:0 0 14px;font-size:clamp(.98rem,1.6vw,1.1rem);line-height:1.45}}
.card img.mot{{float:right;width:64px;height:64px;margin:0 0 6px 10px}}
.switch{{display:flex;gap:10px;flex-wrap:wrap}}
.switch button{{font:700 1rem/1.1 "Bricolage Grotesque",system-ui,sans-serif;padding:10px 14px;border:3px solid var(--ink);background:#fff;color:var(--ink);cursor:pointer;box-shadow:4px 4px 0 var(--ink);text-align:left;min-width:150px}}
.switch button small{{display:block;font:400 .72rem/1.3 "Space Mono",monospace;margin-top:2px}}
.switch button[aria-pressed="true"]#btn-fraser{{background:{FR2}}}
.switch button[aria-pressed="true"]#btn-eden{{background:{ED2}}}
.switch button:focus-visible{{outline:3px solid #2340FF;outline-offset:3px}}
.cue{{position:absolute;left:50%;bottom:22px;transform:translateX(-50%);background:var(--paper);border:3px solid var(--ink);box-shadow:4px 4px 0 var(--ink);padding:8px 14px;font-family:"Space Mono",monospace;font-weight:700;font-size:.85rem;white-space:nowrap}}
.cue .arrow{{display:inline-block;margin-left:6px}}
.after{{max-width:720px;margin:48px auto;padding:0 20px;font-family:"Space Mono",monospace;font-size:.85rem}}
@media (max-width:640px){{.card{{padding:16px}} .card img.mot{{width:48px;height:48px}} .switch button{{min-width:0;flex:1}}}}
</style></head>
<body data-river="fraser">
<section class="stage" aria-label="Opening frame">
{svg("fraser-scene",fraser,"Illustration: the Fraser's source in the Rockies, with snowy peaks, a glacier, forest, ski tracks in the snow, and the young river running down the valley.")}
{svg("eden-scene",eden,"Illustration: the Cumbrian fells with Blencathra on the skyline, dry-stone walls, heather and gorse, Swaledale sheep, and becks joining the young river.")}
<div class="card">
<img class="mot" src="motif.svg" alt="">
<div class="eyebrow">Portfolio project · R · D3 · open data</div>
<h1>Source to Sea: <span class="f">two</span> <span class="e">rivers.</span></h1>
<p class="lede" id="lede">Follow the Fraser from the Rockies to the Salish Sea: floods, smoke, and salmon, told with open data.</p>
<div class="switch" role="group" aria-label="Choose a river">
<button id="btn-fraser" type="button" aria-pressed="true">Fraser<small>British Columbia</small></button>
<button id="btn-eden" type="button" aria-pressed="false">Eden<small>Cumbria</small></button>
</div></div>
<div class="cue" id="cue">Scroll to follow the Fraser<span class="arrow" aria-hidden="true">↓</span></div>
</section>
<p class="after">(The story would start here: the picture stays pinned and the camera travels down the river.)</p>
<script>
const LEDE={{fraser:"Follow the Fraser from the Rockies to the Salish Sea: floods, smoke, and salmon, told with open data.",
 eden:"Follow the Eden from the Cumbrian fells to the Solway Firth. The Eden's chapters are coming."}};
const CUE={{fraser:"Scroll to follow the Fraser",eden:"The Eden's story is coming"}};
function pick(r){{document.body.dataset.river=r;
 document.getElementById("btn-fraser").setAttribute("aria-pressed",r==="fraser");
 document.getElementById("btn-eden").setAttribute("aria-pressed",r==="eden");
 document.getElementById("lede").textContent=LEDE[r];
 document.getElementById("cue").firstChild.textContent=CUE[r];
 document.querySelector("#cue .arrow").style.visibility=r==="fraser"?"visible":"hidden";}}
document.getElementById("btn-fraser").onclick=()=>pick("fraser");
document.getElementById("btn-eden").onclick=()=>pick("eden");
</script></body></html>'''
open('/root/hero/hero-test.html','w').write(html)
print(len(html))
