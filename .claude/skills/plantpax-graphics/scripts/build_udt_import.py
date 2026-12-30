"""Build a Designer tag-import JSON (OPC UDT + demo instances) for one PlantPAX AOI type.

Input: one AOI instance's OPC folder that the user dragged from the OPC browser into the [default]
provider. On disk it lives at config/resources/core/ignition/tag-definition/default/<sample>/ as
nested tags.json files with opcItemPath "ns=1;s=[PlantPAX_PLC]<sample>.<member>".

Usage (from the data directory):
  python .claude/skills/plantpax-graphics/scripts/build_udt_import.py --obj P_DIn --sample ZS_201 \
      --instances ZS_201,ZS_202 [--plc PlantPAX_PLC] [--out For_Claude/P_DIn_tags_import.json]

Output format (import in Designer Tag Browser at the provider root, collision policy Overwrite):
  {"tags":[{"name":"_types_","tagType":"Folder","tags":[{"name":"PlantPAX","tagType":"Folder","tags":[UDT]}]},
           {"name":"PlantPAX_Demo","tagType":"Folder","tags":[instances]}]}
"""
import argparse
import json
import os
import re
import sys

DATA = r"C:\Program Files\Inductive Automation\Ignition2\data"
TD = os.path.join(DATA, r"config\resources\core\ignition\tag-definition\default")


def build(d, rel, prefix, skipped):
    out = []
    tj = os.path.join(d, "tags.json")
    items = json.load(open(tj, encoding="utf-8")) if os.path.exists(tj) else []
    for x in items:
        if x.get("tagType") != "AtomicTag":
            continue
        if x["name"].startswith("Wrk_"):
            skipped.append(rel + x["name"])
            continue
        p = x.get("opcItemPath", "")
        if isinstance(p, dict):
            p = p.get("binding", "")
        if not p.startswith(prefix):
            sys.exit("unexpected opcItemPath %r (expected prefix %r)" % (p, prefix))
        member = p[len(prefix):]
        out.append({"name": x["name"], "tagType": "AtomicTag", "valueSource": "opc",
                    "dataType": x.get("dataType", "Float4"), "opcServer": "Ignition OPC UA Server",
                    "opcItemPath": {"bindType": "parameter", "binding": "ns=1;s=[{PLC}]{AOITag}." + member}})
    for s in sorted(os.listdir(d)):
        sp = os.path.join(d, s)
        if os.path.isdir(sp):
            if s.startswith("Wrk_"):
                skipped.append(rel + s + "/")
                continue
            out.append({"name": s, "tagType": "Folder", "tags": build(sp, rel + s + "/", prefix, skipped)})
    return sorted(out, key=lambda t: (t["tagType"] != "Folder", t["name"].lower()))


def names(d, rel=""):
    s = set()
    tj = os.path.join(d, "tags.json")
    if os.path.exists(tj):
        for x in json.load(open(tj, encoding="utf-8")):
            s.add(rel + x["name"])
    for c in os.listdir(d):
        if os.path.isdir(os.path.join(d, c)):
            s |= names(os.path.join(d, c), rel + c + "/")
    return s


def count(ts):
    return sum(count(t["tags"]) if t["tagType"] == "Folder" else 1 for t in ts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--obj", required=True, help="AOI type, e.g. P_DIn")
    ap.add_argument("--sample", required=True, help="dragged-in instance folder under [default]")
    ap.add_argument("--instances", default="", help="comma list of AOI tag names for demo instances")
    ap.add_argument("--plc", default="PlantPAX_PLC")
    ap.add_argument("--out")
    ap.add_argument("--history", default="Val", help="comma list of top-level members to historize (faceplate trends)")
    ap.add_argument("--provider", default="Historian", help="gateway history provider name")
    a = ap.parse_args()

    src = os.path.join(TD, a.sample)
    if not os.path.isdir(src):
        sys.exit("sample folder not found: %s (drag one instance from the OPC browser into [default] first)" % src)
    prefix = "ns=1;s=[%s]%s." % (a.plc, a.sample)
    skipped = []
    tags = build(src, "", prefix, skipped)
    udt = {"name": a.obj, "tagType": "UdtType",
           "documentation": "PlantPAX %s AOI. Every member is an OPC tag on [{PLC}]{AOITag}.<member>; "
                            "sub-objects (P_Alarm, P_Gate, ...) are folders. Wrk_* members omitted." % a.obj,
           "parameters": {"PLC": {"dataType": "String", "value": a.plc},
                          "AOITag": {"dataType": "String", "value": ""}},
           "tags": tags}
    hist = [h.strip() for h in a.history.split(",") if h.strip()]
    for t in tags:
        if t["name"] in hist and t["tagType"] == "AtomicTag":
            t["historyEnabled"] = True
            t["historyProvider"] = a.provider
    insts = [n.strip() for n in a.instances.split(",") if n.strip()]
    inst = [{"name": n, "tagType": "UdtInstance", "typeId": "PlantPAX/" + a.obj,
             "parameters": {"PLC": {"dataType": "String", "value": a.plc},
                            "AOITag": {"dataType": "String", "value": n}}} for n in insts]
    doc = {"tags": [{"name": "_types_", "tagType": "Folder",
                     "tags": [{"name": "PlantPAX", "tagType": "Folder", "tags": [udt]}]}]}
    if inst:
        doc["tags"].append({"name": "PlantPAX_Demo", "tagType": "Folder", "tags": inst})
    out = a.out or os.path.join(DATA, "For_Claude", "%s_tags_import.json" % a.obj)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    print("UDT %s: %d members, %d skipped (Wrk_*) -> %s" % (a.obj, count(tags), len(skipped), out))

    base = names(src)
    for n in insts:
        p = os.path.join(TD, n)
        if n != a.sample and os.path.isdir(p):
            print("  %s: %s" % (n, "same structure" if names(p) == base else "DIFFERS from sample"))
    print("Remind the user: delete the dragged raw OPC folder(s) after importing, they duplicate the UDT instances.")


if __name__ == "__main__":
    main()
