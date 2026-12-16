"""
OJOS V8 — Stroke Grouper / Glyph Recompiler
Requires: Pillow, numpy, opencv-python
No OCR or language model. It performs geometric grouping only.

Pipeline:
1) adaptive Otsu binarization
2) directional gap-bridging (horizontal/vertical morphology)
3) connected-stroke extraction
4) x-projection segmentation at several gap thresholds
5) glyph-cell recompilation: normalize each group into a common-height tile
"""
from PIL import Image, ImageOps, ImageDraw
import numpy as np
import cv2, os, json, argparse

def otsu_mask(image):
    gray = np.array(image.convert("L"))
    t, inv = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return gray, inv, float(t)

def bridge_strokes(mask, h_gap=3, v_gap=3):
    # Close only short gaps along the principal stroke directions.
    kh = cv2.getStructuringElement(cv2.MORPH_RECT, (max(1,h_gap), 1))
    kv = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(1,v_gap)))
    h = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kh)
    v = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kv)
    # Combine both directional repairs without globally thickening all strokes.
    return cv2.bitwise_or(h, v)

def connected_strokes(mask, min_area=2):
    n, labels, stats, centers = cv2.connectedComponentsWithStats((mask > 0).astype("uint8"), 8)
    comps = []
    for x,y,w,h,area in stats[1:]:
        if area >= min_area:
            comps.append({"x":int(x),"y":int(y),"w":int(w),"h":int(h),"area":int(area)})
    return sorted(comps, key=lambda c:(c["x"],c["y"]))

def projection_groups(mask, max_blank_gap=2, min_width=2):
    # Group x-columns after long horizontal rules have been suppressed.
    active = np.where((mask > 0).sum(axis=0) > 0)[0]
    if not len(active): return []
    groups=[]; start=prev=int(active[0])
    for x in active[1:]:
        x=int(x)
        if x-prev-1 > max_blank_gap:
            if prev-start+1 >= min_width: groups.append((start,prev+1))
            start=x
        prev=x
    if prev-start+1 >= min_width: groups.append((start,prev+1))
    return groups

def recompile(mask, groups, height=72, pad=8):
    # Each geometric group becomes an isolated, height-normalized glyph candidate.
    tiles=[]
    for i,(x0,x1) in enumerate(groups,1):
        crop=mask[:,x0:x1]
        ys,xs=np.where(crop>0)
        if not len(xs): continue
        y0,y1=int(ys.min()),int(ys.max())+1
        crop=crop[y0:y1,:]
        h,w=crop.shape
        scale=(height-2*pad)/max(1,h)
        nw=max(1,round(w*scale)); nh=max(1,round(h*scale))
        pil=Image.fromarray(crop).resize((nw,nh),Image.Resampling.NEAREST)
        tile=Image.new("L",(nw+2*pad,height),255)
        tile.paste(ImageOps.invert(pil), (pad,(height-nh)//2))
        tiles.append((i,tile,(x0,x1,y0,y1)))
    return tiles

def contact_sheet(tiles, columns=8, gap=8):
    if not tiles: return Image.new("RGB",(300,100),"white")
    cw=max(t.width for _,t,_ in tiles); ch=max(t.height for _,t,_ in tiles)
    rows=(len(tiles)+columns-1)//columns
    sheet=Image.new("RGB",(columns*(cw+gap)+gap,rows*(ch+24+gap)+gap),"white")
    d=ImageDraw.Draw(sheet)
    for j,(idx,t,box) in enumerate(tiles):
        x=gap+(j%columns)*(cw+gap); y=gap+(j//columns)*(ch+24+gap)
        sheet.paste(t.convert("RGB"),(x,y))
        d.text((x,y+ch+3),f"{idx}: x{box[0]}-{box[1]}",fill="black")
    return sheet

def run(input_path, output_dir, h_gap=3, v_gap=3, gaps=(1,3,5,8)):
    os.makedirs(output_dir,exist_ok=True)
    image=Image.open(input_path).convert("RGB")
    gray, raw, threshold=otsu_mask(image)
    repaired=bridge_strokes(raw,h_gap,v_gap)
    comps=connected_strokes(repaired)
    Image.fromarray(raw).save(os.path.join(output_dir,"v8_01_otsu.png"))
    Image.fromarray(repaired).save(os.path.join(output_dir,"v8_02_bridged_strokes.png"))
    # Component map: bounding boxes show which fragments are connected after repair.
    comp_vis=Image.fromarray(255-repaired).convert("RGB")
    d=ImageDraw.Draw(comp_vis)
    for c in comps:
        d.rectangle((c["x"],c["y"],c["x"]+c["w"]-1,c["y"]+c["h"]-1),outline=(220,40,40),width=1)
    comp_vis.save(os.path.join(output_dir,"v8_03_components.png"))
    report={"threshold":threshold,"input_size":list(image.size),
            "bridge":{"horizontal":h_gap,"vertical":v_gap},
            "component_count":len(comps),"components":comps,"segmentations":{}}
    # Long horizontal bars can bridge several neighboring glyphs.
    # Detect them separately, suppress them for x-projection only, but retain
    # them in the actual glyph crops so the visual form is not discarded.
    horizontal_rules=cv2.morphologyEx(
        repaired, cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT,(max(12,image.width//20),1)))
    projection_mask=cv2.subtract(repaired,horizontal_rules)
    Image.fromarray(projection_mask).save(os.path.join(output_dir,"v8_06_projection_without_long_rules.png"))
    for gap in gaps:
        groups=projection_groups(projection_mask,gap)
        tiles=recompile(repaired,groups)
        sheet=contact_sheet(tiles)
        sheet.save(os.path.join(output_dir,f"v8_04_glyphs_gap_{gap}.png"))
        # overlay segmentation boundaries on original
        overlay=image.copy()
        od=ImageDraw.Draw(overlay)
        for x0,x1 in groups:
            od.line((x0,0,x0,image.height),fill=(220,30,30),width=1)
            od.line((x1-1,0,x1-1,image.height),fill=(30,90,220),width=1)
        overlay.save(os.path.join(output_dir,f"v8_05_boundaries_gap_{gap}.png"))
        report["segmentations"][str(gap)]={"count":len(groups),"groups":[list(g) for g in groups]}
    with open(os.path.join(output_dir,"v8_report.json"),"w") as f:
        json.dump(report,f,indent=2)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("image"); p.add_argument("--out",default="ojos_v8_out")
    p.add_argument("--h-gap",type=int,default=3); p.add_argument("--v-gap",type=int,default=3)
    a=p.parse_args()
    print(json.dumps(run(a.image,a.out,a.h_gap,a.v_gap),indent=2))
