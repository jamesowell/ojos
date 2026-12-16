"""OJOS V9 — Component Graph / Region Recompiler
Geometric analysis only; no OCR, character prediction, or CAPTCHA solving.

V9 changes the grouping unit from occupied x-columns (V8) to connected
components. Components are linked using horizontal proximity plus vertical
alignment/overlap. Long horizontal rules are excluded from graph construction
but retained in the source image and candidate crops where they intersect.
"""
from PIL import Image, ImageOps, ImageDraw
import numpy as np
import cv2, os, json, argparse, zipfile


def otsu_mask(image):
    gray=np.array(image.convert('L'))
    threshold, mask=cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    return mask, float(threshold)


def repair(mask, h_gap=3, v_gap=2):
    kh=cv2.getStructuringElement(cv2.MORPH_RECT,(max(1,h_gap),1))
    kv=cv2.getStructuringElement(cv2.MORPH_RECT,(1,max(1,v_gap)))
    return cv2.bitwise_or(cv2.morphologyEx(mask,cv2.MORPH_CLOSE,kh),
                          cv2.morphologyEx(mask,cv2.MORPH_CLOSE,kv))


def remove_rules(mask, min_length):
    kernel=cv2.getStructuringElement(cv2.MORPH_RECT,(max(3,min_length),1))
    rules=cv2.morphologyEx(mask,cv2.MORPH_OPEN,kernel)
    return cv2.subtract(mask,rules),rules


def components(mask, min_area=2):
    n, labels, stats, centers=cv2.connectedComponentsWithStats((mask>0).astype('uint8'),8)
    out=[]
    for label,(x,y,w,h,area) in enumerate(stats[1:],1):
        if area>=min_area:
            out.append({'id':len(out),'label':label,'x':int(x),'y':int(y),'w':int(w),'h':int(h),'area':int(area),
                        'cx':float(centers[label][0]),'cy':float(centers[label][1])})
    return out


def overlap_ratio(a0,a1,b0,b1):
    inter=max(0,min(a1,b1)-max(a0,b0))
    return inter/max(1,min(a1-a0,b1-b0))


def graph_groups(comps, max_gap=5, min_vertical_overlap=0.18, max_center_delta=0.72):
    """Connected components become graph nodes; compatible neighbors are linked."""
    n=len(comps); parent=list(range(n))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[rb]=ra
    edges=[]
    ordered=sorted(comps,key=lambda c:c['x'])
    for ii,a in enumerate(ordered):
        for b in ordered[ii+1:]:
            gap=b['x']-(a['x']+a['w'])
            if gap>max_gap: break
            ov=overlap_ratio(a['y'],a['y']+a['h'],b['y'],b['y']+b['h'])
            scale=max(1.0,(a['h']+b['h'])/2)
            center_delta=abs(a['cy']-b['cy'])/scale
            # Either substantial vertical overlap, or close centers for fragments
            # such as dots/stems; reject distant vertically aligned noise.
            compatible=(ov>=min_vertical_overlap) or (center_delta<=max_center_delta)
            if compatible:
                union(a['id'],b['id'])
                edges.append({'a':a['id'],'b':b['id'],'gap':int(gap),
                              'vertical_overlap':round(float(ov),3),
                              'normalized_center_delta':round(float(center_delta),3)})
    buckets={}
    for c in comps: buckets.setdefault(find(c['id']),[]).append(c)
    groups=[]
    for members in buckets.values():
        x0=min(c['x'] for c in members); y0=min(c['y'] for c in members)
        x1=max(c['x']+c['w'] for c in members); y1=max(c['y']+c['h'] for c in members)
        groups.append({'x0':x0,'y0':y0,'x1':x1,'y1':y1,
                       'component_ids':[c['id'] for c in members],
                       'component_count':len(members),
                       'area':sum(c['area'] for c in members)})
    return sorted(groups,key=lambda g:(g['x0'],g['y0'])),edges


def render_candidates(mask, groups, outdir, prefix='v9'):
    tiles=[]
    for i,g in enumerate(groups,1):
        crop=mask[g['y0']:g['y1'],g['x0']:g['x1']]
        if crop.size==0: continue
        h,w=crop.shape; target_h=72; pad=8
        scale=(target_h-2*pad)/max(1,h)
        resized=Image.fromarray(crop).resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.NEAREST)
        tile=Image.new('L',(resized.width+2*pad,target_h),255)
        tile.paste(ImageOps.invert(resized),(pad,(target_h-resized.height)//2))
        tiles.append((i,tile,g))
        tile.save(os.path.join(outdir,f'{prefix}_candidate_{i:03d}.png'))
    if tiles:
        cw=max(t.width for _,t,_ in tiles); ch=72; cols=8; gap=8
        rows=(len(tiles)+cols-1)//cols
        sheet=Image.new('RGB',(cols*(cw+gap)+gap,rows*(ch+22+gap)+gap),'white')
        d=ImageDraw.Draw(sheet)
        for j,(idx,t,g) in enumerate(tiles):
            x=gap+(j%cols)*(cw+gap); y=gap+(j//cols)*(ch+22+gap)
            sheet.paste(t.convert('RGB'),(x,y))
            d.text((x,y+ch+3),f"{idx}: x{g['x0']}-{g['x1']}",fill='black')
        sheet.save(os.path.join(outdir,f'{prefix}_contact_sheet.png'))


def run(input_path, output_dir, h_gap=3, v_gap=2, graph_gap=5, min_area=2):
    os.makedirs(output_dir,exist_ok=True)
    image=Image.open(input_path).convert('RGB')
    raw,threshold=otsu_mask(image)
    repaired=repair(raw,h_gap,v_gap)
    # Suppress long rules only for region analysis; preserve the repaired mask
    # as the source for final candidate crops.
    no_rules,rules=remove_rules(repaired,max(12,image.width//20))
    comps=components(no_rules,min_area)
    groups,edges=graph_groups(comps,max_gap=graph_gap)
    Image.fromarray(raw).save(os.path.join(output_dir,'v9_01_otsu.png'))
    Image.fromarray(repaired).save(os.path.join(output_dir,'v9_02_repaired.png'))
    Image.fromarray(rules).save(os.path.join(output_dir,'v9_03_detected_rules.png'))
    Image.fromarray(no_rules).save(os.path.join(output_dir,'v9_04_analysis_mask.png'))
    vis=Image.fromarray(255-no_rules).convert('RGB'); draw=ImageDraw.Draw(vis)
    palette=[(220,40,40),(30,90,220),(20,150,70),(180,80,180),(220,130,20)]
    for i,g in enumerate(groups):
        draw.rectangle((g['x0'],g['y0'],g['x1']-1,g['y1']-1),outline=palette[i%len(palette)],width=1)
    vis.save(os.path.join(output_dir,'v9_05_region_groups.png'))
    overlay=image.copy(); od=ImageDraw.Draw(overlay)
    for g in groups:
        od.rectangle((g['x0'],g['y0'],g['x1']-1,g['y1']-1),outline=(220,30,30),width=1)
    overlay.save(os.path.join(output_dir,'v9_06_groups_on_original.png'))
    render_candidates(repaired,groups,output_dir)
    report={'version':'V9','method':'connected-component proximity graph',
            'input':os.path.basename(input_path),'input_size':list(image.size),
            'otsu_threshold':threshold,'repair':{'horizontal_gap':h_gap,'vertical_gap':v_gap},
            'graph':{'max_horizontal_gap':graph_gap,'min_area':min_area,
                     'rule_suppression_length':max(12,image.width//20)},
            'component_count':len(comps),'group_count':len(groups),
            'components':comps,'edges':edges,'groups':groups,
            'limitations':['Groups are geometric regions, not verified characters.',
                           'Nearby characters may merge; fragments may split.',
                           'No OCR or semantic interpretation is performed.']}
    with open(os.path.join(output_dir,'v9_report.json'),'w') as f: json.dump(report,f,indent=2)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('--out',default='ojos_v9_out')
    p.add_argument('--h-gap',type=int,default=3); p.add_argument('--v-gap',type=int,default=2)
    p.add_argument('--graph-gap',type=int,default=5); p.add_argument('--min-area',type=int,default=2)
    a=p.parse_args(); print(json.dumps(run(a.image,a.out,a.h_gap,a.v_gap,a.graph_gap,a.min_area),indent=2))
