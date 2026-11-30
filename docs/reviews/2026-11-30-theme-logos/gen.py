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
