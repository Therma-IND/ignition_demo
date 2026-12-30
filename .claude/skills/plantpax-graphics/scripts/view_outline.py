"""Compact outline of a Perspective view.json for auditing against the Rockwell spec.

Prints one line per component: indent, name, type, position, text, then its
bindings (tag members, expressions), and event scripts (first lines).

  python view_outline.py <view dir or view.json> [--events] [--no-bindings]
  python view_outline.py <views root> --members      # every {1}/Member used, per view
"""
import json, os, re, sys

def short(s, n=110):
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= n else s[: n - 3] + "..."

def bind_desc(b):
    t = b.get("type")
    c = b.get("config", {})
    if t == "tag":
        mode = c.get("mode", "")
        p = c.get("tagPath", "")
        bid = " <->" if c.get("bidirectional") else ""
        return f"tag{bid} {p}"
    if t == "expr":
        return "expr " + short(c.get("expression", ""), 140)
    if t == "property":
        return "prop " + c.get("path", "")
    if t == "expr-struct":
        return "struct " + short(json.dumps(c.get("struct", {})), 140)
    return f"{t} {short(json.dumps(c), 80)}"

def iter_bindings(node):
    """yield (propPath, desc) for propConfig + custom bindings."""
    for k, v in (node.get("propConfig") or {}).items():
        if isinstance(v, dict):
            if "binding" in v:
                d = bind_desc(v["binding"])
                tr = v["binding"].get("transforms") or []
                if tr:
                    d += "  [" + ",".join(t.get("type", "?") for t in tr) + "]"
                yield k, d
            if "onChange" in v:
                yield k, "onChange: " + short(v["onChange"].get("script", ""), 120)

def iter_events(node):
    ev = node.get("events") or {}
    for cat, evs in ev.items():
        for name, h in (evs or {}).items():
            hs = h if isinstance(h, list) else [h]
            for x in hs:
                if x.get("type") == "script":
                    yield f"{cat}.{name}", short(x["config"].get("script", ""), 400)
                else:
                    yield f"{cat}.{name}", x.get("type", "") + " " + short(json.dumps(x.get("config", {})), 200)

def pos(node):
    p = node.get("position") or {}
    keys = [k for k in ("x", "y", "width", "height") if k in p]
    if keys:
        return "@" + ",".join(str(p[k]) for k in keys)
    if "basis" in p:
        return f"basis={p['basis']}"
    return ""

def outline(view, show_events=True, show_bind=True):
    out = []
    params = view.get("params", {})
    out.append(f"params: {list(params.keys())}  size: {view.get('props',{}).get('defaultSize')}")
    root = view["root"]
    # view-level custom
    for k, d in iter_bindings(view):
        if show_bind:
            out.append(f"  view.{k}: {d}")
    def walk(n, depth):
        props = n.get("props", {})
        text = props.get("text")
        extra = ""
        if text not in (None, ""):
            extra = f' "{short(text, 50)}"'
        if n.get("type") == "ia.display.view":
            extra += f" -> {props.get('path')} {short(json.dumps(props.get('params', {})), 120)}"
        vis = ""
        if (n.get("meta") or {}).get("visible") is False:
            vis = " [hidden]"
        out.append(f"{'  '*depth}{n.get('meta',{}).get('name')} <{n.get('type','').split('.')[-1]}> {pos(n)}{extra}{vis}")
        if show_bind:
            for k, d in iter_bindings(n):
                out.append(f"{'  '*depth}    . {k}: {d}")
        if show_events:
            for k, s in iter_events(n):
                out.append(f"{'  '*depth}    ! {k}: {s}")
        for c in n.get("children") or []:
            walk(c, depth + 1)
    walk(root, 0)
    return out

def members(view):
    s = json.dumps(view)
    return sorted(set(re.findall(r"\{1\}/([A-Za-z0-9_/]+)", s)))

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    target = a[0]
    if "--members" in a:
        for dp, dn, fn in os.walk(target):
            if "view.json" in fn:
                v = json.load(open(os.path.join(dp, "view.json"), encoding="utf-8"))
                print(os.path.relpath(dp, target), ":", ", ".join(members(v)))
        return
    p = target if target.endswith(".json") else os.path.join(target, "view.json")
    v = json.load(open(p, encoding="utf-8"))
    print("\n".join(outline(v, "--no-events" not in a, "--no-bindings" not in a)))

if __name__ == "__main__":
    main()
