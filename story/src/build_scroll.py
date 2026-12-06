import importlib.util, math, random, json, sys, io, contextlib
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m
H=load('/root/hero/gen.py','hero'); ART=load('/root/art/gen.py','art')
INK,PAPER,COBALT,KELP,LILAC,WHITE,STONE,TOMATO,SUN,PINK=H.INK,H.PAPER,H.COBALT,H.KELP,H.LILAC,H.WHITE,H.STONE,H.TOMATO,H.SUN,H.PINK
S,S3=H.S,H.S3
random.seed(5)
# ---- frame B: the Fraser Canyon (y 900 to 1800) ----
B=[]; A=B.append
A('<defs><pattern id="cdots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="1.6" fill="#111111"/></pattern></defs>')
A(f'<rect x="-40" y="900" width="1680" height="900" fill="{KELP}"/>')
A(f'<rect x="-40" y="900" width="1680" height="900" fill="url(#cdots)" opacity="0.25"/>')
# canyon walls of rock with strata lines
LW="M-40 980 L420 960 Q520 1100 470 1250 Q430 1380 520 1500 Q600 1620 560 1800 L-40 1800 Z"
RW="M1640 990 L1160 960 Q1060 1100 1120 1260 Q1170 1400 1070 1520 Q1000 1640 1060 1800 L1640 1800 Z"
for w in (LW,RW):
    A(f'<path d="{w}" fill="{STONE}" {S}/>')
for y in range(1010,1800,46):
    A(f'<path d="M-40 {y} Q200 {y-14} 420 {y+6}" fill="none" stroke="{INK}" stroke-width="2.5" opacity="0.5"/>')
    A(f'<path d="M1640 {y+20} Q1400 {y+6} 1180 {y+26}" fill="none" stroke="{INK}" stroke-width="2.5" opacity="0.5"/>')
A(f'<path d="{LW}" fill="url(#cdots)" opacity="0.25"/>')
# trees along the canyon rims
for x in range(-20,440,40): A(H.conifer(x,975+random.randint(-6,6),random.randint(40,60)))
for x in range(1180,1660,40): A(H.conifer(x,985+random.randint(-6,6),random.randint(40,60)))
# --- the river's path, and lines alongside it for the railway and the highway ---
RIV=[(804,890),(760,1000),(690,1120),(760,1260),(880,1380),(860,1520),(720,1640),(760,1760),(800,1830)]
c=H.catmull(RIV,14)
def side(off_sign,extra):
    pts=[]
    for i,(x,y) in enumerate(c):
        a=c[max(i-1,0)]; b=c[min(i+1,len(c)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
        nx,ny=-dy/d,dx/d; t=i/(len(c)-1); w=46+14*t**1.3
        pts.append((x+off_sign*nx*(w+extra), y+off_sign*ny*(w+extra)))
    return pts
def poly(pts): return "M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in pts)
def along(pts,frac):
    L=[0]
    for i in range(1,len(pts)): L.append(L[-1]+math.dist(pts[i-1],pts[i]))
    target=frac*L[-1]
    for i in range(1,len(pts)):
        if L[i]>=target:
            t=(target-L[i-1])/((L[i]-L[i-1]) or 1); x=pts[i-1][0]+(pts[i][0]-pts[i-1][0])*t; y=pts[i-1][1]+(pts[i][1]-pts[i-1][1])*t
            ang=math.degrees(math.atan2(pts[i][1]-pts[i-1][1],pts[i][0]-pts[i-1][0])); return x,y,ang
    return pts[-1][0],pts[-1][1],90
def smooth(pts,k=10):
    out=[]
    for i in range(len(pts)):
        w=pts[max(0,i-k):i+k+1]; out.append((sum(p[0] for p in w)/len(w), sum(p[1] for p in w)/len(w)))
    return out
track=[p for p in smooth(side(1,62)) if p[1]>=950]   # left bank
road=[p for p in smooth(side(-1,70)) if p[1]>=950]   # right bank
# the river itself: one continuous ribbon from the glacier to the prairie (no join line)
HERO_RIV=[(828,522),(812,580),(776,640),(800,700),(856,760),(824,840)]
ALL=HERO_RIV+RIV[1:]
cc=H.catmull(ALL,14); Lp=[];Rp=[]
cut=len(H.catmull(HERO_RIV,14))
for i,(x,y) in enumerate(cc):
    a=cc[max(i-1,0)]; b=cc[min(i+1,len(cc)-1)]
    dx,dy=b[0]-a[0],b[1]-a[1]; d=math.hypot(dx,dy) or 1
    nx,ny=-dy/d,dx/d
    w = 6+40*(min(1,i/cut))**1.3 if i<cut else 46+14*((i-cut)/(len(cc)-cut))**1.3
    Lp.append((x+nx*w,y+ny*w)); Rp.append((x-nx*w,y-ny*w))
RIVER_D="M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in Lp+Rp[::-1])+" Z"
A(f'<g clip-path="url(#clipLow)"><path d="{RIVER_D}" fill="{COBALT}" {S}/></g>')
for (x,y) in [(700,1150),(840,1380),(760,1660)]:
    A(f'<path d="M{x} {y} q16 -8 32 0" fill="none" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/>')
# forest strips on both banks
for (x,y) in [(560,1040),(600,1180),(540,1300),(640,1400),(660,1520),(560,1620),(620,1730),(1000,1040),(980,1160),(1010,1290),(1060,1420),(990,1600),(930,1710)]:
    A(H.conifer(x,y,random.randint(40,56)))
# railway along the left bank, with a train following the curve
A(f'<path d="{poly(track)}" fill="none" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
A(f'<path d="{poly(track)}" fill="none" stroke="{STONE}" stroke-width="5" stroke-dasharray="4 9"/>')
for k,(f,col) in enumerate([(0.26,TOMATO),(0.33,SUN),(0.40,SUN),(0.47,SUN)]):
    x,y,ang=along(track,f)
    A(f'<g transform="translate({x:.0f},{y:.0f}) rotate({ang:.0f})"><rect x="-27" y="-14" width="54" height="28" fill="{col}" {S3}/>'
      +(f'<rect x="14" y="-8" width="9" height="16" fill="{INK}"/>' if k==0 else '')+'</g>')
# highway along the right bank, through a tunnel, with a truck
A(f'<path d="{poly(road)}" fill="none" stroke="{INK}" stroke-width="24" stroke-linecap="round"/>')
A(f'<path d="{poly(road)}" fill="none" stroke="#8A8F98" stroke-width="17" stroke-linecap="round"/>')
A(f'<path d="{poly(road)}" fill="none" stroke="{WHITE}" stroke-width="2.5" stroke-dasharray="12 12"/>')
# a tunnel through a rock spur: the road goes in one portal and out the other
def portal(f,turn):
    x,y,ang=along(road,f)
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({ang+turn:.0f})"><path d="M-30 14 L-30 -6 Q-30 -40 0 -40 Q30 -40 30 -6 L30 14 Z" fill="{STONE}" {S}/>'
            f'<path d="M-18 14 L-18 -4 Q-18 -26 0 -26 Q18 -26 18 -4 L18 14 Z" fill="{INK}"/></g>')
# a short tunnel: a band of rock curving over the road for a little way
cover=[along(road,f)[:2] for f in [0.62+0.0045*k for k in range(21)]]
cd="M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in cover)
A(f'<path d="{cd}" fill="none" stroke="{INK}" stroke-width="46" stroke-linecap="butt"/>')
A(f'<path d="{cd}" fill="none" stroke="{STONE}" stroke-width="38" stroke-linecap="butt"/>')
A(f'<path d="{cd}" fill="none" stroke="{INK}" stroke-width="2.5" stroke-dasharray="3 10" opacity="0.5"/>')
# seen from above and upstream, only the downstream mouth faces us: an upright arch where the road comes out
ex,ey,_=along(road,0.72)
A(f'<g transform="translate({ex:.0f},{ey:.0f})"><path d="M-32 16 L-32 -4 Q-32 -40 0 -40 Q32 -40 32 -4 L32 16 Z" fill="{STONE}" {S}/><path d="M-19 16 L-19 -2 Q-19 -26 0 -26 Q19 -26 19 -2 L19 16 Z" fill="{INK}"/></g>')
kx,ky,kang=along(road,0.50)
A(f'<g transform="translate({kx:.0f},{ky:.0f}) rotate({kang:.0f})"><rect x="-26" y="-11" width="40" height="22" fill="{WHITE}" {S3}/><rect x="14" y="-11" width="16" height="22" fill="{TOMATO}" {S3}/></g>')
# Hell's Gate Airtram: cables across the canyon and a red gondola
A(f'<path d="M470 1150 Q790 1215 1120 1170" fill="none" stroke="{INK}" stroke-width="3"/><path d="M470 1162 Q790 1227 1120 1182" fill="none" stroke="{INK}" stroke-width="3"/>')
A(f'<g transform="translate(900,1196)"><line x1="0" y1="0" x2="0" y2="24" {S3}/><rect x="-30" y="22" width="60" height="44" rx="6" fill="{TOMATO}" {S3}/><rect x="-20" y="30" width="16" height="14" fill="{WHITE}" {S3}/><rect x="4" y="30" width="16" height="14" fill="{WHITE}" {S3}/></g>')
# rocks and rapids, and salmon leaping
for (x,y,rx) in [(730,1150,18),(812,1300,16),(890,1450,20),(770,1600,16)]:
    A(f'<path d="M{x-rx-12} {y+4} q{rx+12} -{rx+4} {2*rx+24} 0 q-{rx+12} {rx} -{2*rx+24} 0 Z" fill="{WHITE}" {S3}/>')
    A(f'<path d="M{x-rx} {y+2} Q{x-rx+2} {y-rx} {x} {y-rx} Q{x+rx} {y-rx+2} {x+rx} {y+2} Z" fill="#8A8F98" {S3}/>')
    A(f'<path d="M{x-rx*0.4:.0f} {y-rx*0.6:.0f} q6 -3 12 0" fill="none" stroke="{WHITE}" stroke-width="3" stroke-linecap="round"/>')
def salmon(x,y,ang,sc=0.55):
    return (f'<g transform="translate({x},{y}) rotate({ang}) scale({sc})"><path d="M-40 0 C-22 -22 18 -22 34 0 C18 22 -22 22 -40 0 Z" fill="{TOMATO}" {S}/>'
            f'<path d="M32 0 L50 -14 L46 0 L50 14 Z" fill="{TOMATO}" {S3}/><circle cx="-24" cy="-4" r="3.5" fill="{INK}"/></g>')
A(salmon(850,1430,-35)+salmon(905,1405,-50)+salmon(800,1335,-30))
# mountain goats on ledges of the right canyon wall
def goat(x,y,sc=1,flip=False):
    return (f'<g transform="translate({x},{y}) scale({-sc if flip else sc},{sc})">'
      f'<path d="M1170 0" fill="none"/>'
      f'<line x1="-16" y1="8" x2="-16" y2="30" {S3}/><line x1="-6" y1="8" x2="-6" y2="30" {S3}/><line x1="12" y1="8" x2="12" y2="30" {S3}/><line x1="20" y1="8" x2="20" y2="30" {S3}/>'
      f'<path d="M-26 10 Q-30 -12 -8 -14 L20 -14 Q32 -12 30 10 L26 14 L-22 14 Z" fill="{WHITE}" {S3}/>'
      f'<path d="M24 -10 Q30 -30 42 -26 Q50 -20 46 -6 L40 2 Q34 8 32 0 Z" fill="{WHITE}" {S3}/>'
      f'<path d="M38 -27 q2 -12 -4 -16 M44 -25 q4 -12 0 -16" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
      f'<path d="M40 2 l-2 10 l6 -6" fill="{WHITE}" {S3}/><circle cx="42" cy="-16" r="2.2" fill="{INK}"/>'
      '</g>')
for (lx,ly,lw) in [(1280,1186,150),(1380,1330,130)]:
    A(f'<path d="M{lx-10} {ly+30} L{lx+lw} {ly+30} L{lx+lw-14} {ly+44} L{lx+4} {ly+44} Z" fill="{STONE}" {S3}/>')
A(goat(1330,1186,1.0)+goat(1440,1330,0.9,True))
# bald eagles over the gorge and the left cliff
def eagle(x,y,sc=1.0):
    return (f'<g transform="translate({x},{y}) scale({sc})"><path d="M-60 -10 Q-30 -34 0 -6 Q30 -34 60 -10 Q30 -18 0 6 Q-30 -18 -60 -10 Z" fill="#3B2A1E" {S3}/>'
            f'<circle cx="0" cy="-6" r="9" fill="{WHITE}" {S3}/><path d="M6 -8 l10 3 l-10 3 Z" fill="{SUN}" {S3}/></g>')
A(eagle(1000,1080)+eagle(240,1060,0.8))
# a bridge where the river leaves the mountains and enters the canyon
A(f'<rect x="700" y="896" width="210" height="26" fill="{PAPER}" {S3}/>')
A(f'<path d="M700 896 v-14 M740 896 v-14 M780 896 v-14 M820 896 v-14 M860 896 v-14 M900 896 v-14 M700 882 H910" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
A(f'<path d="M720 922 v40 M890 922 v40" stroke="{INK}" stroke-width="6"/>')
canyon="".join(B)
# ---- frame C: Sumas Prairie (art test), moved down to y 1800 ----
sumas="".join(ART.parts)
# metre marks on the gauge post, placed with the same level-to-height rule the water uses
def y_for(l):
    ST=[(1.8,795),(2.6,772),(3.0,722),(3.4,690),(4.11,645)]
    if l<=ST[0][0]: return ST[0][1]
    for (a,ya),(b,yb) in zip(ST,ST[1:]):
        if l<=b: return ya+(yb-ya)*(l-a)/(b-a)
    return ST[-1][1]
marks=[]
for m in (2,3,4):
    y=y_for(m)
    marks.append(f'<line x1="752" y1="{y:.1f}" x2="802" y2="{y:.1f}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    marks.append(f'<line x1="755" y1="{y:.1f}" x2="799" y2="{y:.1f}" stroke="{TOMATO}" stroke-width="2.5" stroke-linecap="round"/>')
    marks.append(f'<rect x="808" y="{y-13:.1f}" width="50" height="26" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    marks.append(f'<text x="833" y="{y+6:.1f}" text-anchor="middle" font-family="Space Mono, monospace" font-weight="700" font-size="17" fill="{INK}">{m} m</text>')
sumas+=('<g id="gauge-marks">'+"".join(marks)+'</g>')
# a storm cloud band hides the seam between canyon and prairie
seam=(f'<path d="M-40 1700 Q60 1660 160 1700 Q260 1650 360 1696 Q460 1652 560 1700 Q660 1648 760 1694 Q860 1650 960 1700 Q1060 1652 1160 1696 Q1260 1650 1360 1700 Q1460 1656 1560 1696 Q1620 1680 1640 1690 '
      f'L1640 1880 Q1540 1930 1440 1886 Q1340 1936 1240 1884 Q1140 1934 1040 1886 Q940 1938 840 1884 Q740 1932 640 1888 Q540 1936 440 1884 Q340 1934 240 1888 Q140 1932 -40 1890 Z" fill="{LILAC}" {S}/>'
      f'<path d="M-40 1820 L1640 1820 L1640 1880 Q1540 1930 1440 1886 Q1340 1936 1240 1884 Q1140 1934 1040 1886 Q940 1938 840 1884 Q740 1932 640 1888 Q540 1936 440 1884 Q340 1934 240 1888 Q140 1932 -40 1890 Z" fill="url(#cdots)" opacity="0.3"/>')


def bear(bx,by,sc=1.0,flip=False):
    sx=-sc if flip else sc
    return (f'<g transform="translate({bx},{by}) scale({sx},{sc})">'
      f'<path d="M-70 0 Q-80 -50 -40 -66 Q0 -80 40 -62 Q66 -52 70 -30 L74 0 Z" fill="#2A2A2A" {S}/>'
      f'<rect x="-62" y="-8" width="22" height="34" rx="6" fill="#2A2A2A" {S3}/><rect x="36" y="-8" width="22" height="34" rx="6" fill="#2A2A2A" {S3}/>'
      f'<circle cx="70" cy="-60" r="10" fill="#2A2A2A" {S3}/><circle cx="96" cy="-60" r="10" fill="#2A2A2A" {S3}/>'
      f'<path d="M62 -44 Q84 -74 108 -48 Q118 -36 112 -26 L88 -22 Q66 -24 62 -44 Z" fill="#2A2A2A" {S3}/>'
      f'<path d="M98 -40 Q120 -40 122 -28 Q118 -18 100 -20 Z" fill="#D9B98A" {S3}/>'
      f'<circle cx="121" cy="-29" r="3.4" fill="{INK}"/><circle cx="90" cy="-46" r="3" fill="{PAPER}"/>'
      f'<path d="M-40 -56 Q0 -68 36 -54" fill="none" stroke="{PAPER}" stroke-width="3" stroke-linecap="round" opacity="0.7"/></g>')

# ---- frame D: the dyke near home (Pitt River and Fraser), with layers that haze over in smoke ----
D=[]; A=D.append
SMOKE="#C8AE8E"
A(f'<rect x="-40" y="-40" width="1680" height="980" fill="{PAPER}"/>')
# Coquitlam mountains (left) and Golden Ears (right, with its two "ears")
A(f'<path d="M-40 600 L120 440 L260 480 L380 410 L520 490 L720 600 Z" fill="{LILAC}" {S}/>')
A(f'<path d="M380 410 L260 480 L120 440 L-40 600 L200 600 Z" fill="url(#cdots)" opacity="0.3"/>')
A(f'<path d="M700 600 L880 430 L960 300 L1000 250 L1030 292 L1062 244 L1100 300 L1190 390 L1330 470 L1500 520 L1640 560 L1640 600 Z" fill="{LILAC}" {S}/>')
A(f'<path d="M1000 250 L960 300 L880 430 L700 600 L940 600 L990 320 Z" fill="url(#cdots)" opacity="0.35"/>')
A(f'<path d="M1000 250 L1014 272 L1004 268 L994 280 L986 270 Z" fill="{WHITE}" {S3}/><path d="M1062 244 L1074 264 L1064 260 L1056 270 L1050 262 Z" fill="{WHITE}" {S3}/>')
A(f'<rect id="haze-far" x="-40" y="-40" width="1680" height="660" fill="{SMOKE}" style="opacity:0"/>')
# the sun sits above the far haze, so it glows red through the smoke
A(f'<g id="air-sun"><circle cx="1180" cy="200" r="70" fill="{SUN}" {S}/><circle id="air-sun-red" cx="1180" cy="200" r="70" fill="{TOMATO}" stroke="{INK}" stroke-width="4" style="opacity:0"/></g>')
# forest and farmland
A(f'<path d="M-40 600 L1640 600 L1640 660 L-40 660 Z" fill="{KELP}" {S}/>')
for x in range(-20,1660,30): A(H.conifer(x,612,random.randint(28,40)))
# a muddy bank at the water's edge (the lower Fraser is tidal), with driftwood
MUD="#B89A72"
A(f'<path d="M-40 662 Q200 656 420 664 Q700 672 980 662 Q1300 654 1640 664 L1640 690 L-40 690 Z" fill="{MUD}" {S3}/>')
A(f'<path d="M-40 674 Q400 668 800 678 Q1200 684 1640 674 L1640 690 L-40 690 Z" fill="url(#cdots)" opacity="0.25"/>')
for (x,y,L,ang) in [(140,676,70,-4),(520,680,54,6),(1180,676,80,-3),(1450,679,50,8)]:
    A(f'<g transform="translate({x},{y}) rotate({ang})"><rect x="0" y="-5" width="{L}" height="10" rx="5" fill="#E8D9BF" {S3}/><circle cx="{L-6}" cy="0" r="2" fill="{INK}"/></g>')
for (x,c) in [(860,TOMATO),(930,SUN),(1000,PINK)]:
    A(f'<rect x="{x}" y="628" width="50" height="28" fill="{WHITE}" {S3}/><path d="M{x-6} 634 L{x+25} 612 L{x+56} 634 Z" fill="{c}" {S3}/>')
A(bear(1250,642,0.42,True))
# the river, with a tug pulling a log boom
A(f'<path d="M-40 690 L1640 690 L1640 762 L-40 762 Z" fill="{COBALT}" {S}/>')
for (x,y) in [(80,720),(300,750),(640,712),(1180,746),(1420,718)]:
    A(f'<path d="M{x} {y} q14 -7 28 0 t28 0" fill="none" stroke="{WHITE}" stroke-width="3.5" stroke-linecap="round"/>')
A(f'<g><rect x="760" y="712" width="260" height="40" fill="#B07A45" {S3}/>'+"".join(f'<line x1="{760+k*26}" y1="712" x2="{760+k*26}" y2="752" stroke="{INK}" stroke-width="2"/>' for k in range(1,10))+
  f'<line x1="1020" y1="732" x2="1070" y2="728" {S3}/><path d="M1070 712 L1150 712 L1162 732 L1150 752 L1070 752 Z" fill="{TOMATO}" {S3}/><rect x="1088" y="692" width="36" height="22" fill="{WHITE}" {S3}/><rect x="1100" y="680" width="10" height="14" fill="{INK}"/></g>')
# the dyke trail, with two gravel bikes and a bench
A(f'<path d="M-40 762 L1640 762 L1640 812 L-40 812 Z" fill="{PAPER}" {S3}/>')
A(f'<path d="M-40 766 L1640 766 L1640 808 L-40 808 Z" fill="url(#cdots)" opacity="0.2"/>')
A(f'<path d="M-40 812 L1640 812 L1640 1400 L-40 1400 Z" fill="{KELP}" {S}/>')
A(f'<path d="M-40 860 L1640 860 L1640 1400 L-40 1400 Z" fill="url(#cdots)" opacity="0.3"/>')
def bike(bx,by,col):
    return (f'<g fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">'
      f'<circle cx="{bx}" cy="{by-18}" r="18" fill="{PAPER}"/><circle cx="{bx+64}" cy="{by-18}" r="18" fill="{PAPER}"/>'
      f'<path d="M{bx} {by-18} L{bx+24} {by-52} L{bx+54} {by-50} L{bx+64} {by-18} M{bx+24} {by-52} L{bx+30} {by-18} L{bx} {by-18} M{bx+30} {by-18} L{bx+54} {by-50}" stroke="{col}" stroke-width="5"/>'
      f'<path d="M{bx+20} {by-60} L{bx+32} {by-60} M{bx+54} {by-50} L{bx+52} {by-62} Q{bx+62} {by-66} {bx+64} {by-58}"/></g>')
A(bike(360,804,PINK)+bike(450,804,SUN))
A(f'<g><rect x="600" y="780" width="90" height="10" fill="#B07A45" {S3}/><rect x="600" y="764" width="90" height="10" fill="#B07A45" {S3}/><line x1="610" y1="790" x2="610" y2="806" {S3}/><line x1="680" y1="790" x2="680" y2="806" {S3}/></g>')
for x in range(-20,1640,48):
    y=880+random.randint(-6,8)
    A(f'<path d="M{x} {y} l-6 -16 M{x+6} {y} l2 -20 M{x+12} {y} l8 -16" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')

# drifting smoke clouds over the dyke (shown when the satellite saw smoke overhead)
def puff(x,y,s):
    return f'<path d="M{x} {y} q{-8*s} {-30*s} {24*s} {-30*s} q{10*s} {-26*s} {44*s} {-14*s} q{28*s} {-16*s} {48*s} {10*s} q{32*s} {2*s} {22*s} {34*s} Z" fill="#9C7E5E" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
A('<g id="smoke-puffs" style="opacity:0"><g id="smoke-drift">'+puff(60,250,1.6)+puff(420,190,1.3)+puff(760,300,1.8)+puff(1150,230,1.5)+puff(1450,320,1.4)+puff(-300,300,1.6)+puff(1800,220,1.5)+'</g></g>')
A(bear(820,862,0.8))
A(f'<rect id="haze-near" x="-40" y="-40" width="1680" height="1480" fill="{SMOKE}" style="opacity:0"/>')
air="".join(D)
smokeseam=(f'<path d="M-40 2640 Q80 2600 200 2640 Q320 2596 440 2636 Q560 2600 680 2640 Q800 2596 920 2636 Q1040 2600 1160 2640 Q1280 2596 1400 2636 Q1520 2604 1640 2630 '
      f'L1640 2780 Q1520 2820 1400 2782 Q1280 2826 1160 2784 Q1040 2826 920 2782 Q800 2824 680 2786 Q560 2826 440 2782 Q320 2824 200 2786 Q80 2822 -40 2790 Z" fill="#C8AE8E" {S}/>'
      f'<path d="M-40 2700 L1640 2700 L1640 2780 Q1520 2820 1400 2782 Q1280 2826 1160 2784 Q1040 2826 920 2782 Q800 2824 680 2786 Q560 2826 440 2782 Q320 2824 200 2786 Q80 2822 -40 2790 Z" fill="url(#cdots)" opacity="0.3"/>')

hero_rib,_=H.ribbon([(828,522),(812,580),(776,640),(800,700),(856,760),(824,840),(804,940)],6,46)
fraser_art=H.fraser.replace(f'<path d="{hero_rib}" fill="{COBALT}" {S}/>','')
assert fraser_art!=H.fraser
clips='<defs><clipPath id="clipHigh"><rect x="-40" y="-40" width="1680" height="940.5"/></clipPath><clipPath id="clipLow"><rect x="-40" y="899.5" width="1680" height="2000"/></clipPath></defs>'
big=(f'<svg id="world" viewBox="0 0 1600 4100" role="img" aria-label="Illustration of the Fraser from its glacier source, down the Fraser Canyon, through a storm cloud, to Sumas Prairie farmland, and on to the dykes near Port Coquitlam.">'
     +clips+f'<g id="frameA"><g id="fr">{fraser_art}<g clip-path="url(#clipHigh)"><path d="{RIVER_D}" fill="{COBALT}" {S}/></g></g><g id="ed" style="opacity:0;visibility:hidden">{H.eden}</g></g>'
     +f'<g id="frameC" transform="translate(0,1800)">{sumas}</g>'
     f'<g id="frameD" transform="translate(0,2700)">{air}</g>'
     f'<g id="frameB">{canyon}</g>{seam}{smokeseam}</svg>')
FLOOD=[{"d":d["d"],"lvl":d["lvl"],"nk":d["nk"]} for d in ART.days]
html=open('/root/scroll/template.html').read().replace("%%SVG%%",big).replace("%%DATA%%",json.dumps(FLOOD)).replace("%%SMOKE%%",open("/root/scroll/smoke.json").read())
open('/root/scroll/scroll-test.html','w').write(html)
print(len(html))
