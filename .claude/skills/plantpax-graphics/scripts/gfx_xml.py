"""Summarize a FactoryTalk View SE graphics XML export (Gfx-SE14.xsd) without dumping the raw XML.

Usage:
  python gfx_xml.py FILE.xml --list                 # display settings + top-level groups (GO_* globals)
  python gfx_xml.py FILE.xml --group GO_P_AIn       # compact outline of one group (geometry relative to the group)
  python gfx_xml.py FILE.xml --group GO_P_AIn --json OUT.json   # same data as JSON, for scripted conversion
  python gfx_xml.py FILE.xml --tree                 # names/types of every element (no detail), whole file
  python gfx_xml.py FILE.xml --members              # every #n.Member tag reference, deduplicated
  python gfx_xml.py FILE.xml --colors               # every color used, with counts (map these to the palette)

Standard library only. Coordinates are FTView pixels (left/top/width/height).
"""
import argparse
import collections
import json
import re
import sys
import xml.etree.ElementTree as ET

# Attributes that carry no conversion value
NOISE = {
    "exposeToVba", "isReferenceObject", "wallpaper", "endColor", "gradientStop", "gradientDirection",
    "gradientShadingStyle", "fillEndColor", "fillGradientStop", "fillGradientDirection",
    "fillGradientShadingStyle", "patternStyle", "patternColor", "strikethrough", "italic", "underline",
    "visible", "toolTipText", "fillColorMode", "useGradientStyle",
}
GEOM = ("left", "top", "width", "height")
SKIP_CHILDREN = {"eSignature", "eSignature_1", "eSignature_2", "confirm", "imageSettings", "ability"}
ELEMENTS = {
    "group", "rectangle", "roundedRectangle", "text", "line", "polygon", "polyline", "ellipse", "arc",
    "multistateIndicator", "numericDisplay", "numericInput", "stringDisplay", "stringInput", "button",
    "image", "scale", "panel", "activeX", "gauge", "graph", "trend", "listIndicator", "symbol",
    "bitmap", "wedge", "freeform", "connector", "momentaryButton", "maintainedButton", "latchedButton",
    "interlockedButton", "rampButton", "displayListSelector", "gotoDisplayButton", "closeDisplayButton",
}
REF = re.compile(r"#\d+\.[A-Za-z0-9_\.\[\]]+")


def is_element(e):
    return e.tag in ELEMENTS


def bbox(e):
    """Bounding box of an element; for groups, union of children."""
    if all(e.get(k) is not None for k in GEOM):
        x, y, w, h = (int(float(e.get(k))) for k in GEOM)
        return [x, y, x + w, y + h]
    boxes = [bbox(c) for c in e if is_element(c)]
    boxes = [b for b in boxes if b]
    if not boxes:
        return None
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def params_of(e):
    out = []
    ps = e.find("parameters")
    if ps is not None:
        for p in ps.findall("parameter"):
            out.append({k: v for k, v in p.attrib.items()})
    return out


def brief_attrs(e):
    return {k: v for k, v in e.attrib.items() if k not in NOISE and k not in GEOM and k != "name"}


def anim_summary(a):
    """Reduce one animation element to its essentials."""
    d = {"type": a.tag}
    for k in ("expression", "expressionTrueState", "blinkRate", "min", "max", "minimumValue", "maximumValue",
              "offset", "offsetFrom", "fillDirection", "useMinMaxFromTag"):
        if a.get(k) is not None:
            d[k] = a.get(k)
    for k, v in a.attrib.items():
        if k not in d and k not in NOISE and not k.startswith("gradient"):
            d.setdefault("other", {})[k] = v
    cols = []
    for c in a.iter("color"):
        cols.append({k: c.get(k) for k in ("value", "foreBehavior", "foreColor1", "foreColor2",
                                            "backBehavior", "backColor1", "backColor2") if c.get(k) is not None})
    if cols:
        d["colors"] = cols
    rng = [dict(r.attrib) for r in a.iter() if r is not a and r.tag.endswith("Range")]
    if rng:
        d["ranges"] = rng
    return d


def element_summary(e, ox=0, oy=0, depth=0):
    d = {"type": e.tag, "name": e.get("name")}
    b = bbox(e)
    if b:
        d["x"], d["y"], d["w"], d["h"] = b[0] - ox, b[1] - oy, b[2] - b[0], b[3] - b[1]
    attrs = brief_attrs(e)
    if e.get("toolTipText"):
        attrs["toolTip"] = e.get("toolTipText")
    if attrs:
        d["attrs"] = attrs
    conns = [dict(c.attrib) for c in e.findall("connections/connection")]
    if conns:
        d["connections"] = conns
    anims = e.find("animations")
    if anims is not None:
        d["animations"] = [anim_summary(a) for a in anims]
    sts = e.find("states")
    if sts is not None:
        states = []
        for s in sts.findall("state"):
            st = {k: v for k, v in s.attrib.items() if k not in NOISE and not k.startswith("gradient")}
            cap = s.find("caption")
            if cap is not None and cap.get("caption"):
                st["caption"] = cap.get("caption")
            states.append(st)
        d["states"] = states
    cmds = []
    for c in e.findall("command"):
        keep = {k: v for k, v in c.attrib.items() if k.endswith("Action") and v}
        if keep:
            cmds.append(keep)
    up = e.find("up")
    if up is not None:
        cap = up.find("caption")
        if cap is not None and cap.get("caption"):
            d["caption"] = cap.get("caption")
        img = up.find("imageSettings")
        if img is not None and img.get("imageName"):
            d["image"] = img.get("imageName")
    if cmds:
        d["commands"] = cmds
    cap = e.find("caption")
    if cap is not None and cap.get("caption"):
        d["caption"] = cap.get("caption")
    if e.tag == "image" and e.get("imageName"):
        d["image"] = e.get("imageName")
    ps = params_of(e)
    if ps:
        d["parameters"] = ps
    kids = [element_summary(c, ox, oy, depth + 1) for c in e if is_element(c)]
    if kids:
        d["children"] = kids
    return d


def print_outline(d, depth=0):
    ind = "  " * depth
    geo = ""
    if "x" in d:
        geo = " @(%d,%d %dx%d)" % (d["x"], d["y"], d["w"], d["h"])
    line = "%s%s %s%s" % (ind, d["type"], d.get("name"), geo)
    a = d.get("attrs", {})
    bits = []
    for k in ("caption", "fontFamily", "fontSize", "bold", "alignment", "backStyle", "backColor", "foreColor",
              "lineWidth", "format", "digits", "decimalPlaces", "fieldLength", "expression", "toolTip"):
        if k in a:
            bits.append("%s=%s" % (k, a[k]))
    if "caption" in d:
        bits.insert(0, "caption=%r" % d["caption"])
    if "image" in d:
        bits.insert(0, "image=%s" % d["image"])
    if bits:
        line += "  [" + ", ".join(bits) + "]"
    print(line)
    for p in d.get("parameters", []):
        print("%s  param %s = %r  (%s)" % (ind, p.get("name"), p.get("value", ""), p.get("description", "")))
    for c in d.get("connections", []):
        print("%s  conn %s" % (ind, ", ".join("%s=%s" % kv for kv in c.items())))
    for an in d.get("animations", []):
        s = "%s  anim %s" % (ind, an["type"])
        if "expression" in an:
            s += " expr=%s" % an["expression"]
        for k in ("expressionTrueState", "blinkRate", "min", "max", "offset", "fillDirection"):
            if k in an:
                s += " %s=%s" % (k, an[k])
        print(s)
        for c in an.get("colors", []):
            print("%s      %s: fore %s %s/%s  back %s %s/%s" % (
                ind, c.get("value"), c.get("foreBehavior"), c.get("foreColor1"), c.get("foreColor2"),
                c.get("backBehavior"), c.get("backColor1"), c.get("backColor2")))
        for r in an.get("ranges", []):
            print("%s      range %s" % (ind, r))
    for s in d.get("states", []):
        keep = {k: v for k, v in s.items() if k in ("stateId", "value", "caption", "backColor", "foreColor",
                                                    "captionColor", "backStyle", "blink")}
        print("%s  state %s" % (ind, keep))
    for c in d.get("commands", []):
        print("%s  cmd %s" % (ind, c))
    for k in d.get("children", []):
        print_outline(k, depth + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--all", action="store_true", help="with --list: also show non-GO top-level items")
    ap.add_argument("--group")
    ap.add_argument("--json")
    ap.add_argument("--tree", action="store_true")
    ap.add_argument("--members", action="store_true")
    ap.add_argument("--colors", action="store_true")
    a = ap.parse_args()
    root = ET.parse(a.file).getroot()

    if a.list:
        ds = root.find("displaySettings")
        if ds is not None:
            print("display: %sx%s backColor=%s titleBarText=%r" % (ds.get("width"), ds.get("height"),
                                                                   ds.get("backColor"), ds.get("titleBarText")))
        other = collections.Counter()
        for e in root:
            if not is_element(e):
                continue
            if not (e.get("name") or "").startswith("GO_") and not a.all:
                other[e.tag] += 1
                continue
            b = bbox(e)
            n = sum(1 for x in e.iter() if is_element(x))
            geo = "(%d,%d %dx%d)" % (b[0], b[1], b[2] - b[0], b[3] - b[1]) if b else ""
            print("%-10s %-45s %-22s %4d elements" % (e.tag, e.get("name"), geo, n))
            for p in params_of(e):
                print("    param %s  %s" % (p.get("name"), p.get("description", "")))
            if e.get("toolTipText"):
                print("    tooltip %s" % e.get("toolTipText"))
        if other:
            print("(+ non-GO top-level items hidden: %s; use --all to show)" % dict(other))

    if a.group:
        g = next((e for e in root.iter() if is_element(e) and e.get("name") == a.group), None)
        if g is None:
            sys.exit("group %r not found" % a.group)
        b = bbox(g) or [0, 0, 0, 0]
        d = element_summary(g, b[0], b[1])
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1)
            print("wrote", a.json)
        else:
            print_outline(d)

    if a.tree:
        def walk(e, depth):
            for c in e:
                if is_element(c):
                    print("  " * depth + "%s %s" % (c.tag, c.get("name")))
                    walk(c, depth + 1)
        walk(root, 0)

    if a.members:
        refs = collections.Counter()
        for e in root.iter():
            for v in e.attrib.values():
                for m in REF.findall(v):
                    refs[m] += 1
        for m in sorted(refs):
            print("%-50s %d" % (m, refs[m]))

    if a.colors:
        cols = collections.Counter()
        for e in root.iter():
            for k, v in e.attrib.items():
                if "olor" in k and v and not k.startswith("gradient") and not v.isdigit() and v not in ("true", "false"):
                    cols[v] += 1
        for c, n in cols.most_common():
            print("%-14s %d" % (c, n))


if __name__ == "__main__":
    main()
