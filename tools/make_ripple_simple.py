"""Build LTX-2.5_Ripple_Keyframes_Simple.json from the advanced Ripple workflow: switches, subgraphs, tidy layout.

Usage: python tools/make_ripple_simple.py LTX-2.5_Ripple_Keyframes.json LTX-2.5_Ripple_Keyframes_Simple.json [flat_ref.json]
       python tools/make_ripple_simple.py LTX-2.5_Ripple_Keyframes.json LTX-2.5_Ripple_Keyframes_Kandinsky_Simple.json [flat_ref.json] --kandinsky
--kandinsky: Ripple stage 1 at 1920x800, then yKandinsky VSR (vfx_utility) writes the EXRs; no LTX stage 2 / refine / 8K,
no full-res stage 1, no local edit.
The optional third path receives the flat graph (with the new switches) that the simple file must match:
python tools/verify_subgraphs.py LTX-2.5_Ripple_Keyframes_Simple.json flat_ref.json
"""
import copy, json, sys, uuid
KSR = "--kandinsky" in sys.argv
sys.argv = [a for a in sys.argv if a != "--kandinsky"]
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src)); N = {n["id"]: n for n in d["nodes"]}; links = d["links"]; L = {l[0]: l for l in links}
def unlink(lid):
    l = L.pop(lid); links.remove(l)
    N[l[1]]["outputs"][l[2]]["links"].remove(lid); N[l[3]]["inputs"][l[4]]["link"] = None
def link(a, aslot, b, bname):
    A, B = N[a], N[b]; inp = next(x for x in B["inputs"] if x["name"] == bname)
    if inp["link"] is not None: unlink(inp["link"])
    lid = max(L) + 1; l = [lid, a, aslot, b, B["inputs"].index(inp), A["outputs"][aslot]["type"]]
    links.append(l); L[lid] = l; A["outputs"][aslot]["links"].append(lid); inp["link"] = lid
def clone(srcid, nid, title, widgets=None):
    n = copy.deepcopy(N[srcid]); n["id"] = nid; n["title"] = title; n["mode"] = 0; n["flags"] = {}
    for i in n.get("inputs", []): i["link"] = None
    for o in n.get("outputs", []): o["links"] = []
    if widgets is not None: n["widgets_values"] = widgets
    d["nodes"].append(n); N[nid] = n; return n
def source_of(nid, iname):
    i = next(x for x in N[nid]["inputs"] if x["name"] == iname); l = L[i["link"]]; return l[1], l[2]

# ---------- 1. new top-level switches
nid = [300]
def boolean(title, value):
    nid[0] += 1; clone(120, nid[0], title, [value]); return nid[0]
B_KEY1 = boolean("KEY 1", True)
B_KEY2 = boolean("KEY 2", True)
B_KEY3 = boolean("KEY 3", True)
B_S2K = boolean("STAGE-2 KEYS", True)
B_8K = boolean("8K", False)
B_LOCAL = boolean("LOCAL EDIT", False)
N[120]["title"] = "ACEScct"; N[230]["title"] = "FULL-RES"; N[260]["title"] = "REFINE"
def number(title, value):
    nid[0] += 1
    n = dict(id=nid[0], type="PrimitiveFloat", title=title, pos=[0, 0], size=[480, 60], flags={}, mode=0,
             properties={"Node name for S&R": "PrimitiveFloat"}, inputs=[],
             outputs=[dict(name="FLOAT", localized_name="FLOAT", type="FLOAT", links=[])], widgets_values=[value])
    d["nodes"].append(n); N[nid[0]] = n; return nid[0]
F_KEY = [number("KEY 1 strength", 1.0), number("KEY 2 strength", 1.0), number("KEY 3 strength", 1.0)]
F_S2K = number("STAGE-2 KEYS strength", 1.0)
def widget_input(g, name, typ):
    if not any(i["name"] == name for i in N[g]["inputs"]):
        N[g]["inputs"].append(dict(name=name, localized_name=name, type=typ, widget=dict(name=name), link=None))
MATH = {"type": "ComfyMathExpression", "size": [300, 120], "flags": {}, "mode": 0, "properties": {"Node name for S&R": "ComfyMathExpression"},
        "inputs": [dict(label="a", localized_name="values.a", name="values.a", type="FLOAT,INT,BOOLEAN", link=None),
                   dict(label="b", localized_name="values.b", name="values.b", shape=7, type="FLOAT,INT,BOOLEAN", link=None)],
        "outputs": [dict(localized_name="FLOAT", name="FLOAT", type="FLOAT", links=[]), dict(localized_name="INT", name="INT", type="INT", links=[]),
                    dict(localized_name="BOOL", name="BOOL", type="BOOLEAN", links=[])], "widgets_values": ["a - b"]}
# key frame index = frame read by the key's yRead - first frame of the plate
M_IDX = []
for k, y in enumerate((21, 22, 23)):
    nid[0] += 1; m = copy.deepcopy(MATH); m.update(id=nid[0], title=f"KEY {k+1} index = key frame - plate first frame", pos=[0, 0])
    d["nodes"].append(m); N[nid[0]] = m; M_IDX.append(nid[0])
    link(y, 6, nid[0], "values.a"); link(20, 6, nid[0], "values.b")
KEY_GUIDES = {0: [44, 244], 1: [45, 245], 2: [46, 246]}
S2_GUIDES = [131, 132, 133]
for k in range(3):
    for g in KEY_GUIDES[k] + [S2_GUIDES[k]]:
        widget_input(g, "frame_idx", "INT"); widget_input(g, "strength", "FLOAT")
        link(M_IDX[k], 1, g, "frame_idx")
        link(F_S2K if g in S2_GUIDES else F_KEY[k], 0, g, "strength")
        N[g]["title"] = (f"STAGE-2 KEY {k+1} guide" if g in S2_GUIDES else
                         f"{'FULL-RES ' if g >= 244 else ''}KEY {k+1} guide") + " (frame from the key's yRead)"
# stage-2 key n is on when KEY n AND STAGE-2 KEYS: a boolean switch (KEY n ? STAGE-2 KEYS : false)
nid[0] += 1; clone(120, nid[0], "false", [False]); C_FALSE = nid[0]
AND = []
for k, b in enumerate((B_KEY1, B_KEY2, B_KEY3)):
    nid[0] += 1; n = clone(122, nid[0], f"KEY {k+1} and STAGE-2 KEYS", [False]); n["outputs"][0]["type"] = "BOOLEAN"
    link(b, 0, nid[0], "switch"); link(C_FALSE, 0, nid[0], "on_false"); link(B_S2K, 0, nid[0], "on_true"); AND.append(nid[0])
link(B_8K, 0, 107, "switch"); link(B_LOCAL, 0, 71, "switch")
N[107]["title"] = "8K: 4K result or stage 3"; N[71]["title"] = "LOCAL EDIT: result or matte comp"

# ---------- 2. guide toggles: a guide becomes on/off with three lazy switches (positive, negative, latent)
sw_id = [400]
def toggle(g, b):
    N[g]["mode"] = 0
    srcs = [source_of(g, "positive"), source_of(g, "negative"), source_of(g, "latent")]
    for slot, typ in enumerate(("CONDITIONING", "CONDITIONING", "LATENT")):
        users = [(L[x][3], N[L[x][3]]["inputs"][L[x][4]]["name"]) for x in list(N[g]["outputs"][slot]["links"])]
        sw_id[0] += 1; s = sw_id[0]
        n = clone(122, s, f"{N[g]['title'][:24]}: on/off ({'positive' if slot == 0 else 'negative' if slot == 1 else 'latent'})", [False])
        n["outputs"][0]["type"] = typ
        link(b, 0, s, "switch"); link(srcs[slot][0], srcs[slot][1], s, "on_false"); link(g, slot, s, "on_true")
        for u, name in users: link(s, 0, u, name)
        yield s
toggled = {}
for g, b in ((44, B_KEY1), (244, B_KEY1), (45, B_KEY2), (245, B_KEY2), (46, B_KEY3), (246, B_KEY3),
             (131, AND[0]), (132, AND[1]), (133, AND[2])):
    toggled[g] = list(toggle(g, b))

# the final pass (temporal upscaler + light pass) is left out of the simple file: it made the result worse.
# Its output fed the 8K switch; that now takes the stage-2 / full-res image directly.
def remove(nid):
    n = N[nid]
    for i in n.get("inputs", []):
        if i["link"] is not None: unlink(i["link"])
    for o in n.get("outputs", []):
        for lid in list(o["links"]): unlink(lid)
    d["nodes"].remove(n); del N[nid]
for lid in list(N[224]["outputs"][0]["links"]):
    b, name = L[lid][3], N[L[lid][3]]["inputs"][L[lid][4]]["name"]; link(250, 0, b, name)
for i in (210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 223, 224, 225, 226, 227, 228, 229):
    remove(i)

if KSR:
    def raw(nid, typ, title, inputs, outputs, widgets, size, props=None):
        n = dict(id=nid, type=typ, title=title, pos=[0, 0], size=size, flags={}, mode=0,
                 properties=props or {"Node name for S&R": typ},
                 inputs=[dict(name=a, localized_name=a, type=t, link=None) for a, t in inputs],
                 outputs=[dict(name=a, localized_name=a, type=t, links=[]) for a, t in outputs], widgets_values=widgets)
        d["nodes"].append(n); N[nid] = n; return n
    raw(600, "yKandinskyVSRLoader", "yKandinsky VSR Loader", [], [("models", "YKSR_VIDEO")],
        ["kandinsky-sr/kandinsky6_vsr_2.0_distilled2steps_bf16.safetensors", "kandinsky-sr/kandinsky_kvae_3d_2.0_t4s16_bf16.safetensors",
         "kandinsky-sr/kandinsky6_sr_latent_upscaler_x2_bf16.safetensors", "kandinsky-sr/kandinsky6_sr_latent_upscaler_x4_bf16.safetensors", "none"],
        [420, 190], {"Node name for S&R": "yKandinskyVSRLoader", "aux_id": "hbardak/vfx_utility"})
    raw(601, "yKandinskyVSR", "yKandinsky VSR - scale 2x = 3840x1600, 4x = 7680x3200; writes the EXRs",
        [("models", "YKSR_VIDEO"), ("images", "IMAGE")], [("path", "STRING"), ("preview", "IMAGE"), ("info", "STRING")],
        ["2x", 42, "fixed", "ACEScg", "detail transfer", "filmic", 16.0, 1.0, "luma", 0.9, "bicubic",
         "vfx_utility/ksr/ripple.####.exr", 1001, True, "zip", 0.2, "fast", "pixels", 361],
        [440, 660], {"Node name for S&R": "yKandinskyVSR", "aux_id": "hbardak/vfx_utility"})
    raw(602, "PreviewImage", "Kandinsky preview (first frame, display proxy)", [("images", "IMAGE")], [], [], [460, 380])
    raw(603, "PreviewAny", "Kandinsky info (frames, timings, low-frequency error, detail added)", [("source", "*")], [], [], [460, 220])
    nid[0] += 1; m = copy.deepcopy(MATH); m.update(id=604, title="frames without padding = frame count - pad frames", pos=[0, 0])
    d["nodes"].append(m); N[604] = m
    raw(605, "ImageFromBatch", "Cut the padding (LTX needs 8n+1 frames, Kandinsky writes every frame it gets)",
        [("image", "IMAGE")], [("IMAGE", "IMAGE")], [0, 4096], [320, 100])
    widget_input(605, "length", "INT"); widget_input(601, "start_frame", "INT")
    # no full-res path here: the stage-1 preview / result is the 1920x800 stage 1
    for lid in list(N[251]["outputs"][0]["links"]):
        b, name = L[lid][3], N[L[lid][3]]["inputs"][L[lid][4]]["name"]; link(50, 0, b, name)
    link(20, 4, 604, "values.a"); link(20, 8, 604, "values.b"); link(604, 1, 605, "length")
    link(173, 0, 605, "image"); link(600, 0, 601, "models"); link(605, 0, 601, "images"); link(20, 6, 601, "start_frame")
    link(601, 1, 602, "images"); link(601, 2, 603, "source")
    keep, todo = set(), [140, 141, 601, 602, 603]
    while todo:
        i = todo.pop()
        if i in keep: continue
        keep.add(i)
        todo += [L[x["link"]][1] for x in N[i].get("inputs", []) if x.get("link") is not None]
    keep.add(90)
    for i in [n["id"] for n in d["nodes"] if n["id"] not in keep]: remove(i)

FLAT = copy.deepcopy(d)  # reference for the check

# ---------- 3. subgraphs
def sg_nodes(*ids):
    out = []
    for i in ids:
        out.append(i); out += toggled.get(i, [])
    return out
SUBGRAPHS = [
    ("Text encode (prompts)", [9, 10, 11]),
    ("Sizes + encoding switch (sRGB display or ACEScct) + key positions",
     [30, 31, 32, 153, 156, 159, 162, 231, 232, 235] + M_IDX),
    ("Stage 1 - Ripple 1920x800 (keys 1/2/3)", sg_nodes(33, 34, 35, 36, 37, 38, 40, 41, 43, 44, 45, 46, 47, 48, 49, 50)),
    ("Stage 2 - x2 + refine details 3840x1600", sg_nodes(60, 61, 62, 63, 64, 65, 66, 67, 130, 131, 132, 133, 134, 135, 136) + [C_FALSE] + AND),
    ("FULL-RES stage 1 - Ripple tiled at plate size (+ REFINE, path select)",
     sg_nodes(236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251) + [261, 262, 263, 264, 265, 266, 267]),
    ("8K - stage 3 (x2 + refine details 7680x3200)", [100, 101, 102, 103, 104, 105, 106, 107]),
    ("Back to ACEScg (switch) + local edit comp + viewer size", [108, 109, 70, 71, 121, 122, 172, 173, 85]),
]
defs = []
next_root = [500]
next_link = [max(L) + 1000]
def new_lid():
    next_link[0] += 1; return next_link[0]
NAMES = {(20, 0): "plate (ACEScg)", (20, 7): "fps", (24, 1): "matte", (21, 0): "key 1", (22, 0): "key 2", (23, 0): "key 3",
    (151, 0): "plate in display", (152, 0): "plate in ACEScct", (154, 0): "key 1 in display", (155, 0): "key 1 in ACEScct",
    (157, 0): "key 2 in display", (158, 0): "key 2 in ACEScct", (160, 0): "key 3 in display", (161, 0): "key 3 in ACEScct",
    (233, 0): "full-res plate in display", (234, 0): "full-res plate in ACEScct", (170, 0): "result display -> ACEScg",
    (171, 0): "stage-1 preview display -> ACEScg", (120, 0): "WORKING ENCODING", (230, 0): "FULL-RES STAGE 1", (260, 0): "REFINE on", (B_KEY2, 0): "KEY 2 on",
    (B_KEY3, 0): "KEY 3 on", (B_KEY1, 0): "KEY 1 on", (F_KEY[0], 0): "KEY 1 strength",
    (F_KEY[1], 0): "KEY 2 strength", (F_KEY[2], 0): "KEY 3 strength", (F_S2K, 0): "STAGE-2 KEYS strength",
    (M_IDX[0], 1): "key 1 index", (M_IDX[1], 1): "key 2 index", (M_IDX[2], 1): "key 3 index",
    (21, 6): "key 1 frame", (22, 6): "key 2 frame", (23, 6): "key 3 frame", (20, 6): "plate first frame", (B_S2K, 0): "STAGE-2 KEYS on", (210, 0): "FINAL PASS on", (211, 0): "TEMPORAL x2 on",
    (B_8K, 0): "8K on", (B_LOCAL, 0): "LOCAL EDIT on", (5, 0): "text encoder", (7, 0): "prompt stage 1", (8, 0): "prompt stage 2",
    (9, 0): "positive stage 1", (10, 0): "negative", (11, 0): "positive stage 2", (1, 0): "model (distilled)",
    (2, 1): "Ripple guide factor", (3, 1): "refine guide factor", (12, 0): "model stage 1 (Ripple)",
    (13, 0): "model stage 2 (refine)", (14, 0): "VAE (fp32)", (6, 0): "spatial upscaler x2", (212, 0): "temporal upscaler x2",
    (32, 0): "half-res width", (32, 1): "half-res height", (32, 2): "frames", (232, 0): "full-res width",
    (232, 1): "full-res height", (232, 2): "full-res frames", (153, 0): "plate for LTX (half res)", (156, 0): "key 1 for LTX",
    (159, 0): "key 2 for LTX", (162, 0): "key 3 for LTX", (235, 0): "plate for LTX (full res)",
    (40, 0): "stage-1 positive", (40, 1): "stage-1 negative", (47, 0): "sampler (euler)", (48, 0): "sigmas (8 steps)",
    (49, 0): "stage-1 latent", (50, 0): "stage-1 image", (60, 0): "stage-2 positive", (60, 1): "stage-2 negative",
    (66, 0): "stage-2 latent", (67, 0): "stage-2 image", (249, 0): "latent (stage 2 or full-res)",
    (250, 0): "image (stage 2 or full-res)", (251, 0): "stage-1 preview image", (224, 0): "image after final pass",
    (107, 0): "result image (4K or 8K)", (71, 0): "final image (ACEScg)", (85, 0): "viewer image (max 3840)",
    (173, 0): "stage-1 preview (ACEScg)"}
def short(n, slot):
    if n["type"] in {s["id"] for s in defs}:
        return n["outputs"][slot]["name"]
    if (n["id"], slot) in NAMES: return NAMES[(n["id"], slot)]
    t = (n.get("title") or n["type"]).split(" - ")[0].split(" (")[0].split("? ")[0][:34]
    return t + (f" · {n['outputs'][slot]['name']}" if len(n["outputs"]) > 1 else "")
def collapse(name, ids):
    ids = set(ids); u = str(uuid.uuid4())
    inner = [copy.deepcopy(N[i]) for i in sorted(ids)]; I = {n["id"]: n for n in inner}
    internal = [l for l in links if l[1] in ids and l[3] in ids]
    incoming = [l for l in links if l[1] not in ids and l[3] in ids]
    outgoing = [l for l in links if l[1] in ids and l[3] not in ids]
    sg_links = [dict(id=l[0], origin_id=l[1], origin_slot=l[2], target_id=l[3], target_slot=l[4], type=l[5]) for l in internal]
    ins, in_keys, names = [], {}, set()
    def uniq(s):
        b, k = s, 2
        while s in names: s = f"{b} {k}"; k += 1
        names.add(s); return s
    for l in incoming:
        key = (l[1], l[2])
        if key not in in_keys:
            in_keys[key] = len(ins)
            nm = uniq(short(N[l[1]], l[2]))
            ins.append(dict(id=f"{u[:8]}-in-{len(ins)}", name=nm, label=nm, type=l[5], linkIds=[], pos=[260, 60 + 24 * len(ins)]))
        k = in_keys[key]; nl = new_lid()
        sg_links.append(dict(id=nl, origin_id=-10, origin_slot=k, target_id=l[3], target_slot=l[4], type=l[5]))
        ins[k]["linkIds"].append(nl); I[l[3]]["inputs"][l[4]]["link"] = nl
    names = set(); outs, out_keys = [], {}
    for l in outgoing:
        key = (l[1], l[2])
        if key not in out_keys:
            out_keys[key] = len(outs); nm = uniq(short(N[l[1]], l[2])); nl = new_lid()
            outs.append(dict(id=f"{u[:8]}-out-{len(outs)}", name=nm, label=nm, type=l[5], linkIds=[nl], pos=[0, 0]))
            sg_links.append(dict(id=nl, origin_id=l[1], origin_slot=l[2], target_id=-20, target_slot=out_keys[key], type=l[5]))
            I[l[1]]["outputs"][l[2]]["links"].append(nl)
        I[l[1]]["outputs"][l[2]]["links"].remove(l[0])
    # tidy positions inside the subgraph
    mx = min(n["pos"][0] for n in inner); my = min(n["pos"][1] for n in inner)
    for n in inner: n["pos"] = [n["pos"][0] - mx + 420, n["pos"][1] - my + 40]
    right = max(n["pos"][0] + (n.get("size") or [300])[0] for n in inner) + 120
    for k, o in enumerate(outs): o["pos"] = [right + 20, 60 + 24 * k]
    defs.append(dict(id=u, version=1, state=dict(lastGroupId=0, lastNodeId=max(ids), lastLinkId=max(x["id"] for x in sg_links), lastRerouteId=0),
                     revision=0, config={}, name=name,
                     inputNode=dict(id=-10, bounding=[40, 40, 220, 40 + 24 * max(1, len(ins))]),
                     outputNode=dict(id=-20, bounding=[right, 40, 220, 40 + 24 * max(1, len(outs))]),
                     inputs=ins, outputs=outs, widgets=[], nodes=inner, groups=[], links=sg_links, reroutes=[], extra={}))
    # root: replace the nodes by one instance node
    next_root[0] += 1; r = next_root[0]
    inst = dict(id=r, type=u, title=name, pos=[0, 0], size=[400, 46 + 22 * max(len(ins), len(outs))], flags={}, mode=0,
                properties={}, widgets_values=[],
                inputs=[dict(name=i["name"], label=i["label"], type=i["type"], link=None) for i in ins],
                outputs=[dict(name=o["name"], label=o["label"], type=o["type"], links=[]) for o in outs])
    for l in internal: links.remove(l); del L[l[0]]
    for i in ids: d["nodes"].remove(N[i]); del N[i]
    d["nodes"].append(inst); N[r] = inst
    done = set()
    for l in incoming:
        key = (l[1], l[2]); k = in_keys[key]
        if key in done:
            links.remove(l); del L[l[0]]; N[l[1]]["outputs"][l[2]]["links"].remove(l[0]); continue
        done.add(key); l[3] = r; l[4] = k; inst["inputs"][k]["link"] = l[0]
    for l in outgoing:
        k = out_keys[(l[1], l[2])]; l[1] = r; l[2] = k; inst["outputs"][k]["links"].append(l[0])
    return r
if KSR:
    SUBGRAPHS = [(nm, ids) for nm, ids in SUBGRAPHS if not nm.startswith("Back to ACEScg")] + [
        ("Stage-1 result back to ACEScg (switch) + cut the padding", [172, 173, 604, 605])]
    SUBGRAPHS = [(nm.replace(" (sRGB display or ACEScct) + key positions", " + key positions"), [i for i in ids if i in N])
                 for nm, ids in SUBGRAPHS]
    SUBGRAPHS = [(nm, ids) for nm, ids in SUBGRAPHS if ids]
    NAMES.update({(173, 0): "stage-1 result (ACEScg)", (605, 0): "result without padding", (20, 4): "frame count",
                  (20, 8): "pad frames", (50, 0): "stage-1 image", (31, 0): "plate half res (ACEScg)", (172, 0): "stage-1 ACEScct -> ACEScg"})
inst_ids = [collapse(nm, ids) for nm, ids in SUBGRAPHS]

# ---------- 4. root layout
def sz(n): s = n.get("size"); return s if isinstance(s, list) and len(s) >= 2 else [300, 100]
def stack(ids, x, y, gap=40):
    for i in ids:
        N[i]["pos"] = [x, y]; y += sz(N[i])[1] + gap
    return y
groups = []
def group(title, ids, color):
    x0 = min(N[i]["pos"][0] for i in ids) - 20; y0 = min(N[i]["pos"][1] for i in ids) - 80
    x1 = max(N[i]["pos"][0] + sz(N[i])[0] for i in ids) + 20; y1 = max(N[i]["pos"][1] + sz(N[i])[1] for i in ids) + 20
    groups.append(dict(id=len(groups) + 1, title=title, bounding=[x0, y0, x1 - x0, y1 - y0], color=color, font_size=28, flags={}))
for i in (20, 21, 22, 23, 24):
    if i in N: N[i]["size"] = [420, 760]
for i, t in ((20, "PLATE (read)"), (21, "KEY 1 (read) - its frame = its position"), (22, "KEY 2 (read) - its frame = its position"),
             (23, "KEY 3 (read) - its frame = its position"), (24, "MATTE (read, alpha) - LOCAL EDIT only"),
             (7, "PROMPT stage 1 (Ripple)"), (8, "PROMPT stage 2 (refine, look only)")):
    if i in N: N[i]["title"] = t
def present(ids): return [i for i in ids if i in N]
ybottom = stack(present([20, 24]), 0, 0); ybottom = max(ybottom, stack([21, 22, 23], 470, 0))
group("1 · READ  (plate, keys 1/2/3" + (")" if KSR else ", matte)"), present([20, 24, 21, 22, 23]), "#3f789e")
OCIO = present([151, 152, 154, 155, 157, 158, 160, 161, 233, 234, 170, 171])
short_titles = {151: "PLATE -> display", 152: "PLATE -> ACEScct", 154: "KEY 1 -> display", 155: "KEY 1 -> ACEScct",
                157: "KEY 2 -> display", 158: "KEY 2 -> ACEScct", 160: "KEY 3 -> display", 161: "KEY 3 -> ACEScct",
                233: "PLATE full res -> display", 234: "PLATE full res -> ACEScct", 170: "RESULT display -> ACEScg (inverse)",
                171: "PREVIEW display -> ACEScg (inverse)"}
for i in OCIO: N[i]["title"] = short_titles[i]; N[i]["size"] = [420, 260 if N[i]["type"] == "yOCIODisplay" else 140]
stack(present([151, 154, 157, 160, 233, 170]), 0, ybottom + 200); stack(present([152, 155, 158, 161, 234, 171]), 470, ybottom + 200)
group("COLOUR  (yOCIO: set your OCIO config path on each node)", OCIO, "#3f789e")
for i in present([7, 8]): N[i]["size"] = [480, 220]
switches = present([B_KEY1, F_KEY[0], B_KEY2, F_KEY[1], B_KEY3, F_KEY[2], B_S2K, F_S2K, 230, 260, 120, B_8K, B_LOCAL])
for i in switches: N[i]["size"] = [480, 60]
y = stack(present([7, 8]), 980, 0); stack(switches, 980, y + 40, gap=30)
group("2 · SETTINGS  (prompts, keys, switches)", present([7, 8]) + switches, "#8A5A00")
models = present([1, 2, 3, 6, 4, 14, 5, 12, 13])
stack(models, 1540, 0)
group("3 · MODELS  (pick your files)", models, "#4f6f3f")
stack(inst_ids, 2020, 0, gap=60)
group("4 · PROCESS  (subgraphs: double-click to open)", inst_ids, "#555555")
if KSR:
    N[141]["size"] = [900, 760]; N[140]["title"] = "STAGE-1 PREVIEW MOV (sRGB - Display, reference fps)"
    N[141]["title"] = "STAGE-1 PREVIEW viewer (1920x800, before Kandinsky)"
    stack([600, 601], 2520, 0); stack([602, 603], 3000, 0)
    group("5 · UPSCALE  (yKandinsky VSR: writes the final EXRs)", [600, 601, 602, 603], "#7a3f5f")
    stack([140], 3520, 0); stack([141], 3980, 0)
    group("6 · STAGE-1 PREVIEW  (MOV + viewer)", [140, 141], "#7a3f5f")
else:
    for i in (81, 141): N[i]["size"] = [900, 760]
    stack([80, 140], 2520, 0); stack([81, 141], 2980, 0)
    group("5 · OUTPUT  (yWrite + yViewer)", [80, 140, 81, 141], "#7a3f5f")
N[90]["pos"] = [-860, 0]; N[90]["size"] = [820, 1500]
N[90]["widgets_values"] = ["""## LTX-2.5 · LTX Ripple · edited keyframes -> plate (simple layout)

Same workflow as `LTX-2.5_Ripple_Keyframes.json`, reorganised. Left to right:

**1 · READ** - every yRead outputs **linear ACEScg**. SOURCE plate: source = its real colourspace (`sRGB - Display`
for the PNG plate), target ACEScg. KEY 1/2/3: ACEScg -> ACEScg. **The frame you read on a key's yRead is where it goes in the shot**
(index = key frame - plate first frame): to move key 2 to 1047, just read frame 1047 there. MATTE: only read with
LOCAL EDIT on.
**COLOUR** (under READ): the yOCIO conversions. **Set your OCIO config path on each of them** (and on the yRead /
yWrite / yViewer nodes); their menus work since nothing drives the path.

**2 · SETTINGS** - the two prompts, then:
- **KEY 1 / 2 / 3** on/off + **strength** (1.0 = strongest): used in stage 1 and FULL-RES.
- **STAGE-2 KEYS** on/off + **strength**: the full-res keys in stage 2 (only with FULL-RES off); a key also needs its KEY switch.
- **FULL-RES**: on = Ripple tiled at the plate size, full-res keys; off = 1920x800 stage 1 + stage 2.
- **REFINE** (off): with FULL-RES, a same-size refine-details pass guided by the full-res result itself (2 steps,
  0.725 / 0.421875 / 0; tiles, 97-frame windows). Evens out tile patches, adds fine detail, calms shimmer; keeps the edit.
- **ACEScct**: off = LTX works in sRGB display through your OCIO view (default, what Ripple is trained on); on = ACEScct.
- **8K**: stage 3 to 7680x3200. **LOCAL EDIT**: result only inside the matte, original plate outside.

**3 · MODELS** - pick your files: LTX-2.5 distilled, Ripple LoRA (strength 1.35), refine-details LoRA, spatial
upscaler x2, video VAE (non-conv) with fp32 compute, Gemma, KJ preview overrides.

**4 · PROCESS** - subgraphs, double-click to open. Settings that live inside: tile sizes, sigmas, decode tiles,
guide strengths. Out of memory: tiles 1536x1024 (samplers), decode 384/64/64/16.

**5 · OUTPUT** - yWrite (linear ACEScg EXR, 1001 numbering), stage-1 preview MOV (sRGB display, reference fps),
yViewer (result vs plate, longer side capped at 3840) and the stage-1 preview viewer.

**Wires are hidden** (a badge on each slot shows the connection). Show them again: right-click a slot -> Show Link(s).
"""]
if KSR:
    N[90]["widgets_values"] = ["""## LTX-2.5 · LTX Ripple · edited keyframes -> plate, upscaled by Kandinsky (simple layout)

Ripple (LTX-2.5) at 1920x800 with your keys, then **yKandinsky VSR** (vfx_utility) upscales to 3840x1600 (2x) or
7680x3200 (4x) and **writes the EXR sequence itself**, float, in ACEScg. Left to right:

**1 · READ** - PLATE and KEY 1/2/3, all to **linear ACEScg** (plate source = its real colourspace, e.g.
`sRGB - Display` for the PNG plate). **The frame you read on a key's yRead is where it goes in the shot**
(index = key frame - plate first frame): to move key 2 to 1047, read frame 1047 there.
**COLOUR** (under READ): the yOCIO conversions. **Set your OCIO config path on each of them** (and on the yRead /
yWrite / yViewer nodes).

**2 · SETTINGS** - the Ripple prompt, then:
- **KEY 1 / 2 / 3** on/off + **strength** (1.0 = strongest).
- **ACEScct**: off = LTX works in sRGB display through your OCIO view (default, what Ripple is trained on); on = ACEScct.

**3 · MODELS** - LTX-2.5 distilled, Ripple LoRA (strength 1.35), video VAE (non-conv) with fp32 compute, Gemma,
KJ preview override.

**4 · PROCESS** - subgraphs, double-click to open: prompt encode, sizes + key positions, stage 1 (tile size, sigmas,
decode tiles), back to ACEScg + **cut the padding** (LTX needs 8n+1 frames: 123 -> 129; Kandinsky gets 123 again).

**5 · UPSCALE** - **yKandinsky VSR**: `scale` 2x / 4x, `output_path` (EXR sequence, `####` = frame; relative = under
ComfyUI's output folder), `start_frame` comes from the plate's first frame (1001). `input_colorspace` ACEScg,
`mode` detail transfer (keeps the colour and highlights of the Ripple result, takes the fine detail from the model).
Preview = first frame through the display proxy; info = timings, low-frequency error, detail added.
Read the result back with a yRead on the same path. A matte comp (local edit) goes in Nuke.

**6 · STAGE-1 PREVIEW** - the 1920x800 Ripple result before Kandinsky: MOV (sRGB - Display) and viewer.

**Wires are hidden** (a badge on each slot shows the connection). Show them again: right-click a slot -> Show Link(s).

**Models** - LTX-2.5 (huggingface.co/Lightricks/LTX-2.5), Ripple LoRA (huggingface.co/WepeNerd/LTX-Ripple),
Kandinsky VSR (huggingface.co/PedroMarinhoDev/Kandinsky-SR-ComfyUI): diffusion_models/kandinsky-sr, vae/kandinsky-sr,
latent_upscale_models/kandinsky-sr. Custom nodes: vfx_io, vfx_viewer, vfx_utility, ComfyUI-LTXVideo, KJNodes.
"""]
d["groups"] = groups
# hide every wire (frontend link presentation: extra.linkPresentation, per graph); unhide from a slot's menu
d.setdefault("extra", {})
for sg in defs:
    sg["extra"] = dict(sg.get("extra") or {}, linkPresentation={str(x["id"]): {"hidden": True} for x in sg["links"]})
d["definitions"] = {"subgraphs": defs}
d["last_node_id"] = max(max(N), max(max(x["id"] for x in s["nodes"]) for s in defs))
d["last_link_id"] = max([l[0] for l in links] + [x["id"] for s in defs for x in s["links"]])
d["id"] = "5d2a9c71-8e34-4b60-a1f9-3c7e2b8d4f15" if KSR else "0b8e3f6c-4a21-4d7e-9c55-2f1a7b6d9e30"
d["extra"] = {"ds": {"scale": 0.45, "offset": [900, 120]}, "linkPresentation": {str(l[0]): {"hidden": True} for l in links}}
json.dump(d, open(dst, "w"), indent=2)
if len(sys.argv) > 3: json.dump(FLAT, open(sys.argv[3], "w"))
print("root nodes", len(d["nodes"]), "root links", len(links), "subgraphs", [(s["name"][:22], len(s["nodes"]), len(s["inputs"]), len(s["outputs"])) for s in defs])
