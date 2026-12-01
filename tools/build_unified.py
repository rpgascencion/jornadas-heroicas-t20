#!/usr/bin/env python3
"""
Unifica as 3 campanhas completas de Tormenta20 no módulo único `jornadas-heroicas-t20`:
  - Jornada Heroica: Coração de Rubi (6 Aventuras, 86 atores, 81 itens, 76 mapas, 7 diários)
  - Revista Tormenta20: Duelo de Dragões (20 Aventuras, 185 atores, 41 itens, 65 mapas, 24 diários)
  - Jornada Heroica: A Libertação de Valkaria (6 Aventuras, 98 atores, 64 itens, 21 mapas, 24 diários)

Estrutura limpa de compêndios (SEM compêndio solto de criaturas/mapas/diários — criaturas vêm
em suas pastas nativas ao importar cada Aventura!):
  Pasta 1 — Importar Aventuras:
    - packs/coracao-de-rubi-aventuras      (Adventure · 6 Aventuras)
    - packs/duelo-de-dragoes-aventuras     (Adventure · 20 Aventuras)
    - packs/libertacao-de-valkaria-aventuras (Adventure · 6 Aventuras)
  Pasta 2 — Itens, Armas e Recompensas:
    - packs/itens                          (Item · 138 documentos em pastas por campanha)
  Pasta 3 — Distinções, Raças e Origens:
    - packs/distincoes                     (Item · 48 documentos em 5 pastas dedicadas)
"""
import copy, hashlib, json, os, re, shutil, sys, zipfile

BASE = "/home/antigravity/rpgascencion"
OUT = os.path.join(BASE, "jornadas-heroicas-t20")
MOD_ID = "jornadas-heroicas-t20"
MOD_PREFIX = f"modules/{MOD_ID}"

sys.path.insert(0, os.path.join(BASE, "coracao-de-rubi-t20", "tools"))
import ldb

ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
def det_id(seed: str) -> str:
    h = hashlib.sha256(seed.encode("utf-8")).digest()
    return "".join(ALNUM[b % 62] for b in h[:16])

SOURCES = [
    {
        "repo": "coracao-de-rubi-t20",
        "slug": "coracao-de-rubi",
        "label": "Coração de Rubi",
        "color": "#9b1c24",
        "asset_dirs": ["covers", "handouts", "icons", "maps", "tokens"],
        "adv_pack_out": "coracao-de-rubi-aventuras",
    },
    {
        "repo": "duelo-de-dragoes-t20",
        "slug": "duelo-de-dragoes",
        "label": "Duelo de Dragões",
        "color": "#1d4f91",
        "asset_dirs": ["covers", "handouts", "icons", "maps", "tokens"],
        "adv_pack_out": "duelo-de-dragoes-aventuras",
    },
    {
        "repo": "libertacao-de-valkaria-t20",
        "slug": "libertacao-de-valkaria",
        "label": "Libertação de Valkaria",
        "color": "#a32645",
        "asset_dirs": ["assets"],
        "adv_pack_out": "libertacao-de-valkaria-aventuras",
    },
]

REWRITE_RULES = [
    (f"modules/{s['repo']}/", f"{MOD_PREFIX}/assets/{s['slug']}/")
    for s in SOURCES
]

# Folders that belong in packs/distincoes (Distinções, Raças e Origens)
DISTINCOES_FOLDER_MATCHES = (
    "Distinção",
    "Raça",
    "Origem",
)

def read_pack(pack_dir: str):
    raw = ldb.read_log(os.path.join(pack_dir, "000003.log"))
    its = raw.items() if isinstance(raw, dict) else [(e[-2], e[-1]) for e in raw]
    return [
        (k.decode("utf-8") if isinstance(k, bytes) else k,
         v.decode("utf-8") if isinstance(v, bytes) else v)
        for k, v in its
    ]

def write_pack(pack_dir: str, kv_pairs: list):
    if os.path.exists(pack_dir):
        shutil.rmtree(pack_dir)
    os.makedirs(pack_dir, exist_ok=True)
    kv_sorted = sorted(kv_pairs, key=lambda x: x[0])
    ldb.write_log(os.path.join(pack_dir, "000003.log"), kv_sorted, seq=1)
    ref_manifest = os.path.join(BASE, "Reliquias-do-Apocalipse/packs/reliquias/MANIFEST-000002")
    if os.path.exists(ref_manifest):
        shutil.copyfile(ref_manifest, os.path.join(pack_dir, "MANIFEST-000002"))
    else:
        open(os.path.join(pack_dir, "MANIFEST-000002"), "wb").write(b"")
    open(os.path.join(pack_dir, "CURRENT"), "w").write("MANIFEST-000002\n")
    open(os.path.join(pack_dir, "LOCK"), "wb").write(b"")

def rewrite_obj(obj):
    if isinstance(obj, str):
        s = obj
        for old, new in REWRITE_RULES:
            if old in s:
                s = s.replace(old, new)
        return s
    if isinstance(obj, list):
        return [rewrite_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: rewrite_obj(v) for k, v in obj.items()}
    return obj

def make_folder(seed: str, name: str, doc_type: str, sort: int, color: str, parent=None):
    return {
        "_id": det_id("jh:folder:" + seed),
        "name": name,
        "type": doc_type,
        "folder": parent,
        "sorting": "a",
        "sort": sort,
        "color": color,
        "description": "",
        "flags": {},
        "_stats": {"systemId": "tormenta20", "systemVersion": "1.5.025", "coreVersion": "13.341"},
    }

def copy_all_assets():
    assets_root = os.path.join(OUT, "assets")
    if os.path.exists(assets_root):
        shutil.rmtree(assets_root)
    os.makedirs(assets_root, exist_ok=True)
    total_files = 0
    for s in SOURCES:
        src_repo = os.path.join(BASE, s["repo"])
        dst_base = os.path.join(assets_root, s["slug"])
        os.makedirs(dst_base, exist_ok=True)
        for d in s["asset_dirs"]:
            src_d = os.path.join(src_repo, d)
            if os.path.isdir(src_d):
                dst_d = os.path.join(dst_base, d)
                shutil.copytree(src_d, dst_d)
                for _, _, fns in os.walk(dst_d):
                    total_files += len(fns)
    print(f"Copied {total_files} asset files into {assets_root}")

def build_adventure_packs():
    adv_stats = {}
    for s in SOURCES:
        src_pack = os.path.join(BASE, s["repo"], "packs", "aventuras")
        kv_in = read_pack(src_pack)
        kv_out = []
        n_adv = n_act = n_scn = n_jrn = n_itm = 0
        for k, v in kv_in:
            doc = rewrite_obj(json.loads(v))
            if k.startswith("!adventures!"):
                n_adv += 1
                n_act += len(doc.get("actors", []))
                n_scn += len(doc.get("scenes", []))
                n_jrn += len(doc.get("journal", []))
                n_itm += len(doc.get("items", []))
            kv_out.append((k, json.dumps(doc, ensure_ascii=False)))
        dst_pack = os.path.join(OUT, "packs", s["adv_pack_out"])
        write_pack(dst_pack, kv_out)
        adv_stats[s["slug"]] = {"adventures": n_adv, "actors": n_act, "scenes": n_scn, "journals": n_jrn, "items": n_itm}
        print(f"Pack {s['adv_pack_out']:<34}: {n_adv:2d} Adventures ({n_act} actors, {n_scn} scenes, {n_jrn} journals, {n_itm} items)")
    return adv_stats

def build_item_and_distincao_packs():
    itens_kv = []
    dist_kv = []
    itens_count = 0
    dist_count = 0
    itens_ae = 0
    dist_ae = 0
    dist_sort = 100000

    for cidx, s in enumerate(SOURCES):
        src_pack = os.path.join(BASE, s["repo"], "packs", "itens")
        kv_in = read_pack(src_pack)
        old_folders = {}
        items = []
        for k, v in kv_in:
            doc = rewrite_obj(json.loads(v))
            if k.startswith("!folders!"):
                old_folders[doc["_id"]] = doc
            elif k.startswith("!items!"):
                items.append(doc)

        # Create root campaign folder inside packs/itens
        camp_root = make_folder(f"itens:root:{s['slug']}", s["label"], "Item", (cidx + 1) * 100000, s["color"], parent=None)
        itens_kv.append((f"!folders!{camp_root['_id']}", json.dumps(camp_root, ensure_ascii=False)))

        # Map old folder -> new folder in either packs/distincoes or packs/itens
        folder_dest = {}
        for old_fid, fdoc in sorted(old_folders.items(), key=lambda x: x[1].get("sort", 0)):
            fname = fdoc["name"]
            is_dist = any(fname.startswith(p) or f" {p}" in fname or f". {p}" in fname for p in DISTINCOES_FOLDER_MATCHES)
            if is_dist:
                # Strip numeric prefix like "02. " and append campaign label cleanly
                clean_nm = re.sub(r'^\d+\.\s*', '', fname).strip()
                if s["label"] not in clean_nm:
                    clean_nm = f"{clean_nm} ({s['label']})"
                nf = make_folder(f"dist:{s['slug']}:{old_fid}", clean_nm, "Item", dist_sort, fdoc.get("color") or s["color"], parent=None)
                dist_sort += 100000
                dist_kv.append((f"!folders!{nf['_id']}", json.dumps(nf, ensure_ascii=False)))
                folder_dest[old_fid] = ("dist", nf["_id"])
            else:
                clean_nm = re.sub(r'^\d+\.\s*', '', fname).strip()
                nf = make_folder(f"itens:{s['slug']}:{old_fid}", clean_nm, "Item", fdoc.get("sort", 100000), fdoc.get("color") or s["color"], parent=camp_root["_id"])
                itens_kv.append((f"!folders!{nf['_id']}", json.dumps(nf, ensure_ascii=False)))
                folder_dest[old_fid] = ("itens", nf["_id"])

        for it in items:
            # Guarantee globally unique _id across merged campaigns
            new_id = det_id(f"jh:item:{s['slug']}:{it['_id']}:{it['name']}")
            it["_id"] = new_id
            old_f = it.get("folder")
            dest, new_fid = folder_dest.get(old_f, ("itens", camp_root["_id"]))
            it["folder"] = new_fid
            ae_cnt = len(it.get("effects", []))
            if dest == "dist":
                dist_kv.append((f"!items!{new_id}", json.dumps(it, ensure_ascii=False)))
                dist_count += 1
                dist_ae += ae_cnt
            else:
                itens_kv.append((f"!items!{new_id}", json.dumps(it, ensure_ascii=False)))
                itens_count += 1
                itens_ae += ae_cnt

    write_pack(os.path.join(OUT, "packs", "itens"), itens_kv)
    write_pack(os.path.join(OUT, "packs", "distincoes"), dist_kv)
    print(f"Pack itens      : {itens_count:3d} items ({itens_ae} Active Effects)")
    print(f"Pack distincoes : {dist_count:3d} items ({dist_ae} Active Effects)")
    return {"itens": itens_count, "distincoes": dist_count, "ae_total": itens_ae + dist_ae}

def verify_all_packs():
    pack_names = [
        "coracao-de-rubi-aventuras",
        "duelo-de-dragoes-aventuras",
        "libertacao-de-valkaria-aventuras",
        "itens",
        "distincoes",
    ]
    old_refs = []
    missing_files = []
    external_imgs = []
    checked_paths = 0

    IMG_KEYS = {"img", "src", "thumb", "icon"}

    def scan(val, ctx, key_name=""):
        nonlocal checked_paths
        if isinstance(val, str):
            for old, _ in REWRITE_RULES:
                if old in val:
                    old_refs.append((ctx, val[:100]))
            if key_name in IMG_KEYS and val:
                if val.startswith(("http://", "https://")):
                    external_imgs.append((ctx, val[:100]))
                elif val.startswith(MOD_PREFIX + "/"):
                    checked_paths += 1
                    rel = val[len(MOD_PREFIX) + 1:]
                    if not os.path.exists(os.path.join(OUT, rel)):
                        missing_files.append((ctx, val))
            # Also check HTML <img src="...">
            if "<img" in val:
                for m in re.finditer(r'src=["\']([^"\']+)["\']', val):
                    p = m.group(1)
                    if p.startswith(("http://", "https://")):
                        external_imgs.append((ctx + ":html", p[:100]))
                    elif p.startswith(MOD_PREFIX + "/"):
                        checked_paths += 1
                        rel = p[len(MOD_PREFIX) + 1:]
                        if not os.path.exists(os.path.join(OUT, rel)):
                            missing_files.append((ctx + ":html", p))
        elif isinstance(val, list):
            for x in val:
                scan(x, ctx, key_name)
        elif isinstance(val, dict):
            for k, v in val.items():
                scan(v, ctx, k)

    total_records = 0
    for pn in pack_names:
        kv = read_pack(os.path.join(OUT, "packs", pn))
        total_records += len(kv)
        for k, v in kv:
            doc = json.loads(v)
            scan(doc, f"{pn}/{doc.get('name', k)}")

    print("\n=== VERIFICAÇÃO DE INTEGRIDADE — JORNADAS HEROICAS (T20) ===")
    print(f"Total LevelDB records verified: {total_records}")
    print(f"Local asset paths verified    : {checked_paths}")
    print(f"Old module prefix leftovers   : {len(old_refs)}")
    print(f"Missing local asset files     : {len(missing_files)}")
    print(f"External image URLs           : {len(external_imgs)}")
    if old_refs: print("OLD_REFS:", old_refs[:10])
    if missing_files: print("MISSING:", missing_files[:10])
    if external_imgs: print("EXTERNAL:", external_imgs[:10])
    assert not old_refs, "Found old module prefix!"
    assert not missing_files, "Found missing local asset files!"
    assert not external_imgs, "Found external image URLs!"
    print("INTEGRITY CHECK PASSED 100%!")

def build_zip():
    zip_out = os.path.join(OUT, f"{MOD_ID}.zip")
    INCLUDE = ["module.json", "README.md", "scripts", "packs", "assets"]
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in INCLUDE:
            full = os.path.join(OUT, item)
            if os.path.isfile(full):
                zf.write(full, item)
            else:
                for root, dirs, files in os.walk(full):
                    dirs.sort()
                    for fn in sorted(files):
                        fp = os.path.join(root, fn)
                        rel = os.path.relpath(fp, OUT)
                        zf.write(fp, rel)
    sz_mb = os.path.getsize(zip_out) / (1024 * 1024)
    print(f"Built {zip_out}: {sz_mb:.2f} MB")
    assert sz_mb < 99.0, f"Zip too big for GitHub ({sz_mb:.2f} MB)!"

if __name__ == "__main__":
    copy_all_assets()
    build_adventure_packs()
    build_item_and_distincao_packs()
    verify_all_packs()
    build_zip()
