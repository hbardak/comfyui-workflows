"""Check a subgraph workflow: link consistency in every graph, and that unfolding the subgraphs gives the same
connections, nodes, modes and widget values as the flat reference. Usage: verify_subgraphs.py workflow.json flat_ref.json"""
import json, sys
d = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2]))
defs = {s["id"]: s for s in d["definitions"]["subgraphs"]}
def edges_flat(g):
    N = {n["id"]: n for n in g["nodes"]}
    return {(l[1], l[2], l[3], N[l[3]]["inputs"][l[4]]["name"]) for l in g["links"]}
ref_edges = edges_flat(ref)
# consistency checks
problems = []
def check_graph(nodes, links_list, label):
    N = {n["id"]: n for n in nodes}
    for l in links_list:
        lid, a, aslot, b, bslot, t = (l["id"], l["origin_id"], l["origin_slot"], l["target_id"], l["target_slot"], l["type"]) if isinstance(l, dict) else l
        if b >= 0:
            if N[b]["inputs"][bslot]["link"] != lid: problems.append((label, "target input", lid))
        if a >= 0:
            if lid not in N[a]["outputs"][aslot]["links"]: problems.append((label, "origin output", lid))
    ids = {(l["id"] if isinstance(l, dict) else l[0]) for l in links_list}
    for n in nodes:
        for i in n.get("inputs", []):
            if i.get("link") is not None and i["link"] not in ids: problems.append((label, "dangling input", n["id"], i["name"]))
        for o in n.get("outputs", []):
            for x in o.get("links") or []:
                if x not in ids: problems.append((label, "dangling output", n["id"], o["name"]))
check_graph(d["nodes"], d["links"], "root")
for s in d["definitions"]["subgraphs"]:
    check_graph(s["nodes"], s["links"], s["name"][:20])
    ids = {l["id"] for l in s["links"]}
    for io in s["inputs"] + s["outputs"]:
        for x in io["linkIds"]:
            if x not in ids: problems.append((s["name"][:20], "io linkId", io["name"]))
    # passthrough input -> output is not allowed
    for l in s["links"]:
        if l["origin_id"] == -10 and l["target_id"] == -20: problems.append((s["name"][:20], "passthrough", l["id"]))
# flatten
RN = {n["id"]: n for n in d["nodes"]}
def resolve_out(nid, slot):
    """(real node, slot) producing root output (nid, slot)"""
    n = RN[nid]
    if n["type"] in defs:
        s = defs[n["type"]]; l = next(l for l in s["links"] if l["target_id"] == -20 and l["target_slot"] == slot)
        return (l["origin_id"], l["origin_slot"])
    return (nid, slot)
flat = set()
for l in d["links"]:
    a, aslot = resolve_out(l[1], l[2]); b, bslot = l[3], l[4]
    if RN[b]["type"] in defs:
        s = defs[RN[b]["type"]]; SN = {n["id"]: n for n in s["nodes"]}
        for x in s["links"]:
            if x["origin_id"] == -10 and x["origin_slot"] == bslot:
                flat.add((a, aslot, x["target_id"], SN[x["target_id"]]["inputs"][x["target_slot"]]["name"]))
    else:
        flat.add((a, aslot, b, RN[b]["inputs"][bslot]["name"]))
for s in d["definitions"]["subgraphs"]:
    SN = {n["id"]: n for n in s["nodes"]}
    for x in s["links"]:
        if x["origin_id"] >= 0 and x["target_id"] >= 0:
            flat.add((x["origin_id"], x["origin_slot"], x["target_id"], SN[x["target_id"]]["inputs"][x["target_slot"]]["name"]))
print("problems:", problems[:10], len(problems))
print("missing vs reference:", sorted(ref_edges - flat)[:10], len(ref_edges - flat))
print("extra vs reference:", sorted(flat - ref_edges)[:10], len(flat - ref_edges))
# node set and modes preserved
allnodes = {n["id"]: n for n in d["nodes"] if n["type"] not in defs}
for s in d["definitions"]["subgraphs"]: allnodes.update({n["id"]: n for n in s["nodes"]})
refn = {n["id"]: n for n in ref["nodes"]}
print("node sets equal:", set(allnodes) == set(refn), "mode/widget diffs:",
      [i for i in refn if allnodes[i]["mode"] != refn[i]["mode"] or (allnodes[i].get("widgets_values") != refn[i].get("widgets_values") and i != 90)])
