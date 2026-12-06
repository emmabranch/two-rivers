import base64, re
INK="#111111"; PAPER="#F3EEE3"; WHITE="#FFFFFF"; SUN="#FFD23F"
DROP="M60 12 C60 12 26 56 26 80 A34 34 0 0 0 94 80 C94 56 60 12 60 12 Z"
def split_drop(cl, cr_):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="120" height="120">
<defs><pattern id="st" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r="1.05" fill="{INK}"/></pattern>
<clipPath id="d"><path d="{DROP}"/></clipPath></defs>
<g clip-path="url(#d)">
<rect x="0" y="0" width="60" height="120" fill="{cl}"/><rect x="60" y="0" width="60" height="120" fill="{cr_}"/>
<path d="M60 12 C47 30 26 56 26 80 C26 94 33 104 44 110 C36 98 38 66 60 12 Z" fill="url(#st)" opacity="0.5"/>
<g fill="none" stroke-linecap="round">
<path d="M22 84 Q30 76 38 84 T54 84 T70 84 T86 84 T102 84" stroke="{INK}" stroke-width="9"/>
<path d="M22 84 Q30 76 38 84 T54 84 T70 84 T86 84 T102 84" stroke="{WHITE}" stroke-width="4.5"/>
<path d="M22 99 Q30 91 38 99 T54 99 T70 99 T86 99 T102 99" stroke="{INK}" stroke-width="9"/>
<path d="M22 99 Q30 91 38 99 T54 99 T70 99 T86 99 T102 99" stroke="{WHITE}" stroke-width="4.5"/>
</g>
<line x1="60" y1="0" x2="60" y2="77" stroke="{INK}" stroke-width="4"/>
</g>
<path d="{DROP}" fill="none" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
</svg>'''
def uri(svg): return "data:image/svg+xml;base64,"+base64.b64encode(svg.encode()).decode()
def clean(p):
    s=open(p).read(); s=re.sub(r'<metadata>.*?</metadata>','',s,flags=re.S); return re.sub(r'<\?xml[^>]*\?>','',s)
others={k:uri(clean(f'/mnt/user-data/uploads/projects/_brand-kit/motifs/{k}.svg')) for k in ['salmon','seal']}
PAIRS=[
 ("Sockeye pink + Gorse yellow","Fraser: sockeye turn red-pink to spawn","Eden: gorse on the fells",
  ("#C4006A","#FF2E97","#FF5CB8"),("#7D5A00","#FFC800","#FFD23F")),
 ("Glacier teal + Heather pink","Fraser: glacier water","Eden: heather on the fells",
  ("#17707f","#3fb0c2","#93dde8"),("#A3378F","#E063C2","#F59ADF")),
]
cols=""
for name,fr_why,ed_why,F,E in PAIRS:
    svg=split_drop(F[1],E[1]); u=uri(svg)
    open(f'/root/motif/split-{name.split()[0].lower()}.svg','w').write(svg)
    cols+=f'''<section class="col"><h2 class="mname">{name}</h2>
<div class="row big"><div class="tile bigtile"><img src="{u}" width="200" height="200" alt=""><span class="tl">Source to Sea</span></div>
<div class="sizes"><div class="nav"><img src="{u}" width="34" height="34" alt=""><b>Source to Sea</b><span>Story · About</span></div>
<div class="favs"><img src="{u}" width="32" height="32" alt=""><img src="{u}" width="16" height="16" alt=""><span>favicon 32 and 16 px</span></div>
<div class="why"><span class="sw" style="background:{F[1]}"></span>{fr_why}</div><div class="why"><span class="sw" style="background:{E[1]}"></span>{ed_why}</div></div></div>
<div class="sheet"><div class="sheetname">River sheet</div><div class="grid">
<div class="tile"><img src="{others['salmon']}" width="96" height="96" alt=""><span class="tl">Salmon</span></div>
<div class="tile"><img src="{u}" width="96" height="96" alt=""><span class="tl">Source to Sea</span></div>
<div class="tile"><img src="{others['seal']}" width="96" height="96" alt=""><span class="tl">Whales</span></div></div></div>
<div class="hero"><img class="badge" src="{u}" alt="" style="box-shadow:5px 5px 0 {F[2]}">
<div class="eyebrow">Portfolio project · R · D3 · open data</div>
<h2>Source to Sea: <span style="color:{F[2]}">two</span> <span style="color:{E[2]}">rivers.</span></h2>
<p>The <b style="color:{F[2]}">Fraser</b> in British Columbia and the <b style="color:{E[2]}">Eden</b> in Cumbria, from the mountains to the sea.</p>
<div class="btns"><span class="pill" style="background:{F[2]}">Follow the Fraser</span><span class="pill" style="background:{E[2]}">Follow the Eden</span></div></div>
<div class="paperbox"><div class="switch"><span class="on" style="background:{F[1]}">Fraser</span><span>Eden</span></div>
<p class="body">On paper, links and labels use the darker shades: <b style="color:{F[0]}">Fraser text {F[0]}</b> and <b style="color:{E[0]}">Eden text {E[0]}</b>.</p>
<div class="bars"><div style="width:78%;background:{F[1]}"></div><div style="width:52%;background:{E[1]}"></div></div></div>
</section>'''
html=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Two-colour mockups</title><style>
body{{margin:0;background:{PAPER};color:{INK};font-family:"Bricolage Grotesque",system-ui,sans-serif}}
main{{max-width:1240px;margin:0 auto;padding:24px 20px 48px}} h1{{font-weight:800;margin:0 0 4px}} .sub{{font-family:"Space Mono",monospace;font-size:.85rem;margin:0 0 22px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:28px}}
.mname{{font-weight:800;font-size:1.5rem;margin:0 0 12px;border-bottom:3px solid {INK};padding-bottom:6px}}
.row.big{{display:flex;gap:16px;align-items:flex-start;margin-bottom:18px}}
.tile{{background:#fff;border:3px solid {INK};display:flex;flex-direction:column;align-items:center;gap:6px;padding:12px 8px}}
.bigtile{{box-shadow:6px 6px 0 {INK};padding:16px}}
.tl{{font-family:"Space Mono",monospace;font-weight:700;font-size:.8rem;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap}}
.sizes{{display:flex;flex-direction:column;gap:10px;flex:1}} .nav{{display:flex;align-items:center;gap:8px;border:2px solid {INK};padding:8px 10px}} .nav span{{margin-left:auto;font-size:.85rem}}
.favs,.why{{display:flex;align-items:center;gap:10px;font-family:"Space Mono",monospace;font-size:.75rem}}
.sw{{display:inline-block;width:18px;height:18px;border:2px solid {INK}}}
.sheet{{border:3px solid {INK};box-shadow:6px 6px 0 {INK};background:{SUN};padding:14px;margin-bottom:22px}}
.sheetname{{font-family:"Space Mono",monospace;font-weight:700;text-transform:uppercase;letter-spacing:.06em;font-size:.8rem;margin-bottom:8px}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.hero{{position:relative;background:{INK};color:#fff;border:3px solid {INK};box-shadow:8px 8px 0 {INK};padding:24px 150px 24px 22px;margin-bottom:22px}}
.hero p{{margin:0 0 14px}} .badge{{position:absolute;top:18px;right:18px;width:104px;height:104px;background:{PAPER};border:3px solid {INK};padding:10px}}
.eyebrow{{font-family:"Space Mono",monospace;font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;opacity:.85}}
.hero h2{{font-weight:800;font-size:1.9rem;line-height:1.1;margin:8px 0 10px}}
.btns{{display:flex;gap:8px;flex-wrap:wrap}} .pill{{color:{INK};border:2px solid #fff;padding:6px 12px;font-weight:700;font-size:.85rem}}
.paperbox{{border:3px solid {INK};box-shadow:6px 6px 0 {INK};background:#fff;padding:14px}}
.switch{{display:inline-flex;border:2px solid {INK}}} .switch span{{padding:6px 14px;font-weight:700}} .switch .on{{border-right:2px solid {INK}}}
.body{{font-size:.95rem}} .bars div{{height:18px;border:2px solid {INK};margin:6px 0}}
</style></head><body><main><h1>Two rivers, two colours</h1>
<p class="sub">A split raindrop (Fraser left, Eden right) with the two wavy lines, in two colour pairs. Each river keeps its colour all through the story.</p>
<div class="cols">{cols}</div></main></body></html>'''
open('/root/motif/mockups2.html','w').write(html)
