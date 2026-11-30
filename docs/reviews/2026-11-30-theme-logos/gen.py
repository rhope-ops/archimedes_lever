"""Scratch generator for the logo preview (not a kit change). Uses scripts/marks.py functions on the Fulcrum masters."""
import sys,json,math,base64,re,pathlib
sys.path.insert(0,"/home/user/archimedes_lever/scripts")
import marks as M
MK=pathlib.Path("/home/user/archimedes_lever/docs/brand/marks")
entries=json.loads((MK/"marks.json").read_text())["marks"]
UM,AFB,EDGE="#00308F","#00539F","#C9D2DD"
def uri(svg):return "data:image/svg+xml;base64,"+base64.b64encode(svg.encode()).decode()
def tile2(key,inner,centre,bg,letter,scale,edge=None):
    _,sym=M.symbol_pair(inner);sym=M.swap(sym,{M.RING:letter})
    c,e,k=M.TILE_CORNER,512-M.TILE_CORNER,M.TILE_CORNER*0.55228475
    sq=("M{c} 0 H{e} C{a} 0 512 {b} 512 {c} V{e} C512 {a} {a} 512 {e} 512 H{c} C{b} 512 0 {a} 0 {e} V{c} C0 {b} {b} 0 {c} 0 Z").format(c=c,e=e,a=round(e+k,4),b=round(c-k,4))
    ed=f'<path d="{sq}" fill="none" stroke="{edge}" stroke-width="12"></path>' if edge else ""
    return M.page(key,'%s<path d="%s" fill="%s"></path>%s<g transform="translate(256 256) scale(%s) translate(-%.2f -%.2f)">%s</g>'%(M.defs_of(inner,sym),sq,bg,ed,scale,centre[0],centre[1],sym))
def light_emblem(inner,accent):
    rest,_=M.text_group(inner)
    out=M.swap(rest,{M.DISC:"#FFFFFF",M.RING:UM,M.ACCENT:accent,M.GOLD:accent,M.DOTS:UM})
    return M.page("light emblem",out+f'<circle cx="256" cy="256" r="248" fill="none" stroke="{UM}" stroke-width="8"></circle>')
def small2(inner,light=False):
    disc=f'<circle cx="256" cy="256" r="250" fill="{"#FFFFFF" if light else UM}"'+(f' stroke="{UM}" stroke-width="20"' if light else '')+'></circle>'
    pair="".join(M.symbol_pair(inner))
    pair=M.swap(pair,{M.DISC:"#FFFFFF" if light else UM,M.RING:UM if light else "#FFFFFF"})
    return M.page("small",M.defs_of(inner,pair)+disc+f'<g transform="translate(256 256) scale(1.12) translate(-256 -256)">{pair}</g>')
def sigma_simple(inner,light):
    """Sigma without the gear field, dots and phrase: the letter in one ring of 24 cog teeth."""
    pair="".join(M.symbol_pair(inner))
    fg,bg=(UM,"#FFFFFF") if light else ("#FFFFFF",UM)
    pair=M.swap(pair,{M.DISC:bg,M.RING:fg})
    teeth="".join(f'<rect x="248" y="22" width="16" height="30" rx="3" fill="{fg}" transform="rotate({i*15} 256 256)"></rect>' for i in range(24))
    return M.page("sigma simple",M.defs_of(inner,pair)+f'<circle cx="256" cy="256" r="250" fill="{bg}"'+(f' stroke="{UM}" stroke-width="8"' if light else '')+f'></circle>{teeth}<circle cx="256" cy="256" r="206" fill="none" stroke="{fg}" stroke-width="12"></circle><g transform="translate(256 256) scale(1.12) translate(-256 -256)">{pair}</g>')
out={}
for key,e in entries.items():
    if key=="core":continue
    inner=M.body((MK/key/f"{key}-fulcrum.svg").read_text())
    cur={v:(MK/key/f"{key}-{v}.svg").read_text() for v in ["usaf","small-usaf","app-blue","app-cream"]}
    new={"tile_light":tile2(key,inner,e["tile_centre"],"#FFFFFF",UM,M.TILE_SCALE*0.84,EDGE),
         "tile_dark":tile2(key,inner,e["tile_centre"],UM,"#FFFFFF",M.TILE_SCALE*0.84),
         "shortcut":light_emblem(inner,AFB),
         "small":small2(inner),"small_light":small2(inner,True)}
    if key=="sigma":
        new["shortcut"]=sigma_simple(inner,True);new["emblem_dark"]=sigma_simple(inner,False)
    out[key]={"name":e["name"],"project":e["project"],"cur":{k:uri(v) for k,v in cur.items()},"new":{k:uri(v) for k,v in new.items()}}
    for k,v in new.items():(pathlib.Path(__file__).parent/f"{key}-{k}.svg").write_text(v)
json.dump(out,open(pathlib.Path(__file__).parent/"logos.json","w"))
print({k:round(len(json.dumps(v))/1024) for k,v in out.items()},"KB")

# ---- round 2: Sigma rework, inverted shortcuts, tiles with the distinct element ----
PALE,YEL="#BFD4F5","#FFCD00"
def strip_dots(t):
    t=re.sub(r'<(circle|path)\b[^>]*fill="%s"[^>]*?(?:/>|>(?:</\1>)?)'%M.DOTS,"",t)
    t=re.sub(r'<g [^>]*fill="%s"[^>]*>.*?</g>'%M.DOTS,"",t,flags=re.S)
    return re.sub(r'<path\b[^>]*'+M.DOT_PATH.pattern+r'[^>]*?(?:/>|>(?:</path>)?)',"",t)
def inverted_emblem(inner):
    rest,_=M.text_group(inner)
    return M.page("inverted emblem",M.swap(rest,{M.DISC:UM,M.RING:"#FFFFFF",M.ACCENT:PALE,M.GOLD:PALE,M.DOTS:"#FFFFFF"}))
def gear(cx,cy,r_in,band,teeth,tooth_w,tooth_h,col):
    t="".join(f'<rect x="{cx-tooth_w/2:.1f}" y="{cy-r_in-band/2-tooth_h:.1f}" width="{tooth_w}" height="{tooth_h+band/2}" rx="3" fill="{col}" transform="rotate({i*360/teeth:.2f} {cx} {cy})"></rect>' for i in range(teeth))
    return t+f'<circle cx="{cx}" cy="{cy}" r="{r_in}" fill="none" stroke="{col}" stroke-width="{band}"></circle>'
def sigma_v2(inner,centre,disc,ring,sym,acc,with_ring=True):
    pair="".join(M.symbol_pair(inner));pair=M.swap(pair,{M.DISC:disc,M.RING:sym})
    keyl=f'<circle cx="256" cy="256" r="230" fill="none" stroke="{ring}" stroke-width="8"></circle>' if with_ring else ""
    edge=f' stroke="{UM}" stroke-width="8"' if disc=="#FFFFFF" else ""
    return (f'<circle cx="256" cy="256" r="248" fill="{disc}"{edge}></circle>{keyl}'+gear(256,256,178,18,36,16,22,acc)+
            f'<g transform="translate(256 256) scale(1.02) translate(-{centre[0]:.2f} -{centre[1]:.2f})">{pair}</g>')
def element_body(inner,bg,fg,acc):
    rest,_=M.text_group(inner);rest=rest.replace(M.disc_and_ring(inner),"");rest=strip_dots(rest)
    return M.swap(rest,{M.DISC:bg,M.RING:fg,M.ACCENT:acc,M.GOLD:acc})
def sq_path():
    c,e,k=M.TILE_CORNER,512-M.TILE_CORNER,M.TILE_CORNER*0.55228475
    return ("M{c} 0 H{e} C{a} 0 512 {b} 512 {c} V{e} C512 {a} {a} 512 {e} 512 H{c} C{b} 512 0 {a} 0 {e} V{c} C0 {b} {b} 0 {c} 0 Z").format(c=c,e=e,a=round(e+k,4),b=round(c-k,4))
def element_tile(key,inner,centre,light):
    bg,fg,acc=("#FFFFFF",UM,AFB) if light else (UM,"#FFFFFF",YEL)
    ed=f'<path d="{sq_path()}" fill="none" stroke="{EDGE}" stroke-width="12"></path>' if light else ""
    if key=="sigma":
        pair="".join(M.symbol_pair(inner));pair=M.swap(pair,{M.DISC:bg,M.RING:fg})
        content=gear(256,256,196,20,36,18,26,acc)+f'<g transform="translate(256 256) scale(1.2) translate(-{centre[0]:.2f} -{centre[1]:.2f})">{pair}</g>'
    else:
        sc=0.98 if key=="delta" else 1.13
        content=f'<g transform="translate(256 256) scale({sc}) translate(-256 -256)">{element_body(inner,bg,fg,acc)}</g>'
    return M.page(key+" element tile",f'<path d="{sq_path()}" fill="{bg}"></path>{ed}{content}')
for key,e in entries.items():
    if key=="core":continue
    inner=M.body((MK/key/f"{key}-fulcrum.svg").read_text())
    n=out[key]["new"]
    v={"inverted":inverted_emblem(inner),"tile_el_light":element_tile(key,inner,e["tile_centre"],True),"tile_el_dark":element_tile(key,inner,e["tile_centre"],False)}
    if key=="sigma":
        v["shortcut"]=M.page("sigma v2",sigma_v2(inner,e["tile_centre"],"#FFFFFF",UM,UM,AFB))
        v["inverted"]=M.page("sigma v2 inv",sigma_v2(inner,e["tile_centre"],UM,"#FFFFFF","#FFFFFF",PALE))
        v["emblem_dark"]=M.page("sigma v2 yellow",sigma_v2(inner,e["tile_centre"],UM,"#FFFFFF","#FFFFFF",YEL))
    for k,s in v.items():
        n[k]=uri(s);(pathlib.Path(__file__).parent/f"{key}-{k}.svg").write_text(s)
json.dump(out,open(pathlib.Path(__file__).parent/"logos.json","w"))
print("round2",{k:round(len(json.dumps(v))/1024) for k,v in out.items()},"KB")

# ---- round 3: one-path gear, Sigma centred on its bowl, element tiles with dotted lines ----
BOWL=(256.2,254.7)  # centre of the sigma's round bowl in master units (ink box x 167.0-345.3, bowl top 158.4, bottom 351.0)
def gear_path(cx,cy,r_root,r_tip,teeth,col,r_hole):
    """One filled gear ring: trapezoid teeth on a root circle, with a round hole (even-odd)."""
    pts=[];n=teeth
    for i in range(n):
        a0=2*math.pi*i/n;w=2*math.pi/n
        for frac,r in ((0.0,r_root),(0.18,r_tip),(0.50,r_tip),(0.68,r_root)):
            a=a0+frac*w-math.pi/2;pts.append(f"{cx+r*math.cos(a):.2f} {cy+r*math.sin(a):.2f}")
    outer="M"+" L".join(pts)+" Z"
    hole=f"M{cx+r_hole} {cy} A{r_hole} {r_hole} 0 1 0 {cx-r_hole} {cy} A{r_hole} {r_hole} 0 1 0 {cx+r_hole} {cy} Z"
    return f'<path d="{outer} {hole}" fill="{col}" fill-rule="evenodd"></path>'
def sigma_v3(inner,disc,ring,sym,acc,scale=1.0):
    pair="".join(M.symbol_pair(inner));pair=M.swap(pair,{M.DISC:disc,M.RING:sym})
    edge=f' stroke="{UM}" stroke-width="8"' if disc=="#FFFFFF" else ""
    return (f'<circle cx="256" cy="256" r="248" fill="{disc}"{edge}></circle><circle cx="256" cy="256" r="230" fill="none" stroke="{ring}" stroke-width="8"></circle>'
            +gear_path(256,256,186,212,30,acc,162)+f'<g transform="translate(256 256) scale({scale}) translate(-{BOWL[0]} -{BOWL[1]})">{pair}</g>')
def element_tile3(key,inner,light,dots):
    bg,fg,acc=("#FFFFFF",UM,AFB) if light else (UM,"#FFFFFF",YEL)
    ed=f'<path d="{sq_path()}" fill="none" stroke="{EDGE}" stroke-width="12"></path>' if light else ""
    if key=="sigma":
        pair="".join(M.symbol_pair(inner));pair=M.swap(pair,{M.DISC:bg,M.RING:fg})
        dot="".join(f'<circle cx="{256+150*math.cos(2*math.pi*i/40):.1f}" cy="{256+150*math.sin(2*math.pi*i/40):.1f}" r="3.5" fill="{fg}" fill-opacity="0.6"></circle>' for i in range(40)) if dots else ""
        content=gear_path(256,256,200,232,30,acc,174)+dot+f'<g transform="translate(256 256) scale(1.12) translate(-{BOWL[0]} -{BOWL[1]})">{pair}</g>'
    else:
        rest,_=M.text_group(inner);rest=rest.replace(M.disc_and_ring(inner),"")
        if not dots:
            body=M.swap(strip_dots(rest),{M.DISC:bg,M.RING:fg,M.ACCENT:acc,M.GOLD:acc,M.DOTS:fg})
        else:  # the kit's USAF swap sets each dot to 75 % opacity; then map USAF colours to this tile
            body=M.swap(M.usaf_swap(rest),{"#00308F":bg,"#FFFFFF":fg,"#FFCD00":acc})
        sc=0.98 if key=="delta" else 1.13
        content=f'<g transform="translate(256 256) scale({sc}) translate(-256 -256)">{body}</g>'
    return M.page(key+" element tile",f'<path d="{sq_path()}" fill="{bg}"></path>{ed}{content}')
for key,e in entries.items():
    if key=="core":continue
    inner=M.body((MK/key/f"{key}-fulcrum.svg").read_text())
    n=out[key]["new"]
    v={"tile_el_light":element_tile3(key,inner,True,False),"tile_el_dark":element_tile3(key,inner,False,False),
       "tile_dot_light":element_tile3(key,inner,True,True),"tile_dot_dark":element_tile3(key,inner,False,True)}
    if key=="sigma":
        v["shortcut"]=M.page("sigma v3",sigma_v3(inner,"#FFFFFF",UM,UM,AFB))
        v["inverted"]=M.page("sigma v3 inv",sigma_v3(inner,UM,"#FFFFFF","#FFFFFF",PALE))
        v["emblem_dark"]=M.page("sigma v3 yellow",sigma_v3(inner,UM,"#FFFFFF","#FFFFFF",YEL))
        _,sym=M.symbol_pair(inner)
        for nm,(bg,fg,ed) in {"tile_light":("#FFFFFF",UM,EDGE),"tile_dark":(UM,"#FFFFFF",None)}.items():
            s2=M.swap(sym,{M.RING:fg});edp=f'<path d="{sq_path()}" fill="none" stroke="{ed}" stroke-width="12"></path>' if ed else ""
            v[nm]=M.page("sigma tile",f'<path d="{sq_path()}" fill="{bg}"></path>{edp}<g transform="translate(256 256) scale({M.TILE_SCALE*0.84}) translate(-{BOWL[0]} -{BOWL[1]})">{s2}</g>')
    for k,s in v.items():
        n[k]=uri(s);(pathlib.Path(__file__).parent/f"{key}-{k}.svg").write_text(s)
json.dump(out,open(pathlib.Path(__file__).parent/"logos.json","w"))
print("round3 ok")
