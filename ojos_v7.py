"""
OJOS V7 — banco de pruebas ciegas multi-estímulo.
Crea estímulos opacos y una clave separada. No incluye reconocimiento automático.
Requiere Pillow y ojos_v6.py en el mismo directorio.
"""
from PIL import Image
import os, json, random, uuid, zipfile
from ojos_v6 import explore, select_diverse

def create_blind_package(image, answer, output_dir, seed=7, limit=12):
    os.makedirs(output_dir,exist_ok=True)
    stimuli_dir=os.path.join(output_dir,"stimuli")
    os.makedirs(stimuli_dir,exist_ok=True)
    candidates=select_diverse(explore(image),limit=limit)
    rng=random.Random(seed); rng.shuffle(candidates)
    trial_id=uuid.uuid4().hex[:8]
    key={"trial_id":trial_id,"answer":str(answer),"items":[]}
    for i,item in enumerate(candidates,1):
        filename=f"sample_{i:02d}.png"
        item["image"].save(os.path.join(stimuli_dir,filename))
        key["items"].append({"file":filename,"transform":item["name"],
          "metrics":{k:v for k,v in item.items() if k not in ("image",)}})
    with open(os.path.join(output_dir,"answer_key.json"),"w",encoding="utf-8") as f:
        json.dump(key,f,ensure_ascii=False,indent=2)
    with open(os.path.join(output_dir,"instructions.txt"),"w",encoding="utf-8") as f:
        f.write(
          "OJOS V7 — PRUEBA CIEGA\\n"
          "Comparte SOLO la carpeta stimuli con el intérprete.\\n"
          "No compartas answer_key.json ni reveles el texto objetivo.\\n"
          "Para cada archivo, registra exactamente lo que lees; si no sabes, escribe ABSTENCION.\\n"
          "No permitas que el intérprete compare con la clave ni vea otras respuestas.\\n"
          "Después de bloquear las respuestas, abre answer_key.json y evalúa.\\n")
    return {"trial_id":trial_id,"stimuli_dir":stimuli_dir,
            "key_path":os.path.join(output_dir,"answer_key.json"),
            "count":len(candidates)}

def evaluate(key_path, guesses):
    with open(key_path,encoding="utf-8") as f: key=json.load(f)
    norm=lambda s:"".join(str(s).upper().split())
    rows=[]
    for item in key["items"]:
        guess=guesses.get(item["file"],"")
        rows.append({"file":item["file"],"transform":item["transform"],
          "guess":str(guess),"correct":norm(guess)==norm(key["answer"]),
          "abstained":not str(guess).strip() or norm(guess)=="ABSTENCION"})
    n=len(rows); attempted=[r for r in rows if not r["abstained"]]
    return {"trial_id":key["trial_id"],"n":n,
      "correct":sum(r["correct"] for r in rows),
      "accuracy_all":round(sum(r["correct"] for r in rows)/n,3) if n else 0,
      "accuracy_attempted":round(sum(r["correct"] for r in attempted)/len(attempted),3) if attempted else None,
      "abstentions":sum(r["abstained"] for r in rows),"rows":rows}

def export_stimuli_zip(package, zip_path):
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(package["stimuli_dir"])):
            z.write(os.path.join(package["stimuli_dir"],fn),arcname=f"stimuli/{fn}")
    return zip_path
