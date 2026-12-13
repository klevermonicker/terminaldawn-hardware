"""Convert the Cheapino KiCad PCB into JSON (Edge.Cuts outline + footprint positions).

Usage: python3 kicad_to_json.py cheapino.kicad_pcb out.json
Source used for cad/data/cheapino_v2_pcb.json: github.com/tompi/cheapino @ e4bc9a9757a9d196e0dc6d3e3f453ae633bf1b60
Coordinates are KiCad millimetres (Y points down).
"""
import re, sys, math, json
src = open(sys.argv[1]).read()

def sexpr_blocks(text, head):
    out=[]; i=0
    pat = "(" + head
    while True:
        i = text.find(pat, i)
        if i < 0: break
        if text[i+len(pat)] not in " \n\t": i+=1; continue
        d=0; j=i
        while True:
            c=text[j]
            if c=='(': d+=1
            elif c==')':
                d-=1
                if d==0: break
            j+=1
        out.append(text[i:j+1]); i=j+1
    return out

def pt(blk, key):
    m = re.search(r"\(%s\s+([-\d.]+)\s+([-\d.]+)" % key, blk)
    return (float(m.group(1)), float(m.group(2))) if m else None

segs=[]
for kind in ("gr_line","gr_arc"):
    for b in sexpr_blocks(src, kind):
        if "Edge.Cuts" not in b: continue
        s,e = pt(b,"start"), pt(b,"end")
        if kind=="gr_line": segs.append([s,e])
        else:
            m = pt(b,"mid")
            # circle through s,m,e
            ax,ay=s; bx,by=m; cx,cy=e
            d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
            ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
            uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
            r=math.hypot(ax-ux,ay-uy)
            a0=math.atan2(ay-uy,ax-ux); am=math.atan2(by-uy,bx-ux); a1=math.atan2(cy-uy,cx-ux)
            def norm(a): return a%(2*math.pi)
            # determine direction s->m->e
            ccw = norm(am-a0) < norm(a1-a0)
            sweep = norm(a1-a0) if ccw else -norm(a0-a1)
            n=max(4,int(abs(sweep)*r/0.5))
            segs.append([(ux+r*math.cos(a0+sweep*k/n), uy+r*math.sin(a0+sweep*k/n)) for k in range(n+1)])
# chain segments
def close(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])<0.02
poly=list(segs.pop(0))
while segs:
    for i,s in enumerate(segs):
        if close(s[0],poly[-1]): poly+=s[1:]; segs.pop(i); break
        if close(s[-1],poly[-1]): poly+=s[::-1][1:]; segs.pop(i); break
    else:
        print("UNCHAINED", len(segs), file=sys.stderr); break
xs=[p[0] for p in poly]; ys=[p[1] for p in poly]
print("outline bbox", min(xs),max(xs),min(ys),max(ys), "size", max(xs)-min(xs), max(ys)-min(ys), "pts", len(poly), file=sys.stderr)

fps=[]
for b in sexpr_blocks(src,"footprint"):
    name=re.match(r'\(footprint\s+"([^"]+)"',b).group(1)
    at=re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)",b)
    ref=re.search(r'\(property\s+"Reference"\s+"([^"]+)"',b) or re.search(r'fp_text reference "?([^"\s]+)',b)
    fps.append(dict(name=name, ref=ref.group(1) if ref else "?", x=float(at.group(1)), y=float(at.group(2)), rot=float(at.group(3) or 0)))
json.dump(dict(outline=poly, footprints=fps), open(sys.argv[2],"w"))
from collections import Counter
print(Counter(f["name"] for f in fps), file=sys.stderr)
for f in fps:
    if not re.search(r"Diode|D_SOD|Kailh_socket", f["name"]): print(f["ref"], f["name"], f["x"], f["y"], f["rot"], file=sys.stderr)
