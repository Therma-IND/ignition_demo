"""Builders for Ignition 8.3 Perspective view.json files, in the conventions of the PlantPAX project.

Import from a scratchpad build script:
    import sys; sys.path.insert(0, r"C:\\Program Files\\Inductive Automation\\Ignition2\\data\\.claude\\skills\\plantpax-graphics\\scripts")
    from view_helpers import *

Every builder returns a plain dict (a component). Positions are coord-container pixels.
Tag bindings are indirect on {view.params.tagPath} with flat member names ("Cfg_EU", "HiHi/Val_Notify").
"""
import copy
import json
import os

DATA = r"C:\Program Files\Inductive Automation\Ignition2\data"
VIEWS = os.path.join(DATA, r"projects\PlantPAX\com.inductiveautomation.perspective\views\PlantPAX")

# ---- Palette (taken from the P_AIn Perspective views; never use FTView colors) ----
C = {
    "page_bg": "#E4E4E4", "header_bg": "#F4F4F4", "popup_bg": "#E0E0E0", "nav_bg": "#B9B9B9",
    "nav_icon": "#505050", "text": "#000000", "caption": "#555555", "faint": "#9A9A9A",
    "inactive_bg": "#D0D0D0", "glyph": "#333333", "btn_border": "#999999",
    "btn_off": "#D8D8D8", "tab_off": "#C8C8C8", "btn_on": "#FFFFFF",
    "pv": "#0033CC", "accent": "#0070C0", "outline": "#404040",
    "sev_low": "#00B0F0", "sev_med": "#FFD400", "sev_high": "#FF7F00", "sev_urgent": "#E00000",
    "q_good": "#7FD17F", "q_test": "#80C0FF", "q_uncertain": "#FFF3B0", "q_disabled": "#B0B0B0",
    "q_bad": "#E040E0", "cfg_err": "#FF66FF", "maint": "#FFA500", "shelved": "#80C0FF",
    "suppressed": "#C8A8FF", "disabled": "#B0B0B0", "bar": "#4A86C5",
}
SEV_COLOR_EXPR = ('switch({view.custom.Sev},1,"#00B0F0",2,"#FFD400",3,"#FF7F00",4,"#E00000","#404040")')
SRCQ_COLORS = {1: "#7FD17F", 10: "#80C0FF", 16: "#FFF3B0", 18: "#80C0FF", 19: "#B0B0B0",
               32: "#E040E0", 34: "#E040E0", 35: "#E040E0"}


# ---- bindings ----
def expr(e):
    return {"binding": {"config": {"expression": e}, "type": "expr"}}


def prop(path, bidir=False):
    cfg = {"path": path}
    if bidir:
        cfg["bidirectional"] = True
    return {"binding": {"config": cfg, "type": "property"}}


def tagb(member, bidir=False):
    cfg = {"fallbackDelay": 2.5, "mode": "indirect",
           "references": {"1": "{view.params.tagPath}"}, "tagPath": "{1}/" + member}
    if bidir:
        cfg["bidirectional"] = True
    return {"binding": {"config": cfg, "type": "tag"}}


def with_script_transform(binding, code):
    """Script transforms go INSIDE binding (not beside it)."""
    binding["binding"].setdefault("transforms", []).append({"type": "script", "code": code})
    return binding


def map_transform(binding, mapping, fallback):
    binding["binding"].setdefault("transforms", []).append({
        "type": "map", "inputType": "scalar", "outputType": "scalar", "fallback": fallback,
        "mappings": [{"input": k, "output": v} for k, v in mapping.items()]})
    return binding


def _base(type_, name, x, y, w, h, vis=None):
    c = {"meta": {"name": name}, "position": {"x": x, "y": y, "width": w, "height": h},
         "props": {}, "type": type_}
    if vis:
        c["propConfig"] = {"meta.visible": expr(vis)}
    return c


def pc(c):
    return c.setdefault("propConfig", {})


# ---- components ----
def label(name, text, x, y, w, h, vis=None, bold=False, align="left", size="12px", color="#000000",
          text_expr=None, style=None):
    c = _base("ia.display.label", name, x, y, w, h, vis)
    c["props"] = {"text": text, "textStyle": {"textAlign": align},
                  "style": {"color": color, "fontSize": size, "fontWeight": "bold" if bold else "normal",
                            "overflow": "hidden", "whiteSpace": "nowrap"}}
    if style:
        c["props"]["style"].update(style)
    if text_expr:
        pc(c)["props.text"] = expr(text_expr)
    return c


def value_label(name, value_expr, x, y, w, h, vis=None, size="15px"):
    """Read-only value: blue bold, right aligned, NO white background or border (user preference)."""
    return label(name, "", x, y, w, h, vis, bold=True, align="right", size=size, color=C["pv"],
                 text_expr=value_expr, style={"paddingRight": "4px"})


def num(name, member, x, y, w, h, vis=None, fmt="0.###", enabled_expr=None):
    c = _base("ia.input.numeric-entry-field", name, x, y, w, h, vis)
    c["props"] = {"decimalFormat": fmt, "style": {"fontSize": "12px"}}
    pc(c)["props.value"] = tagb(member, bidir=True)
    if enabled_expr:
        pc(c)["props.enabled"] = expr(enabled_expr)
    return c


def text_field(name, member, x, y, w, h, vis=None):
    c = _base("ia.input.text-field", name, x, y, w, h, vis)
    c["props"] = {"style": {"fontSize": "12px"}}
    pc(c)["props.text"] = tagb(member, bidir=True)
    return c


def checkbox(name, text, x, y, w, vis=None, member=None, h=26):
    c = _base("ia.input.checkbox", name, x, y, w, h, vis)
    c["props"] = {"text": text, "style": {"fontSize": "12px"}}
    if member:
        pc(c)["props.selected"] = tagb(member, bidir=True)
    return c


def inverted_checkbox(name, text, x, y, w, custom_prop, member, vis=None):
    """Checkbox shown as NOT <member> (e.g. Cfg_NoSubstPV). Needs view custom prop bound to the member."""
    c = checkbox(name, text, x, y, w, vis)
    sel = expr("!{view.custom.%s}" % custom_prop)
    sel["onChange"] = {"enabled": None, "script":
                       "\tif origin != 'Browser':\n\t\treturn\n"
                       "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [not currentValue.value])" % member}
    pc(c)["props.selected"] = sel
    return c


def button(name, text, x, y, w, h, script, vis=None, enabled_expr=None, icon=None, tooltip=None):
    c = _base("ia.input.button", name, x, y, w, h, vis)
    c["props"] = {"text": text, "style": {"fontSize": "12px"}}
    if icon:
        c["props"]["image"] = {"icon": {"path": icon, "color": C["glyph"]}, "width": 24, "height": 24}
        c["props"]["style"].update({"backgroundColor": C["btn_off"], "borderColor": C["btn_border"],
                                    "borderStyle": "solid", "borderWidth": "1px", "padding": "0px"})
    if tooltip:
        c["meta"]["tooltip"] = {"enabled": True, "text": tooltip}
    c["events"] = {"component": {"onActionPerformed": {"config": {"script": script}, "scope": "G", "type": "script"}}}
    if enabled_expr:
        pc(c)["props.enabled"] = expr(enabled_expr)
    return c


def cmd_button(name, text, x, y, w, h, cmd_member, rdy_member=None, vis=None):
    """PlantPAX command: pulse <cmd_member> True; enabled by the matching ready bit."""
    script = "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [True])" % cmd_member
    b = button(name, text, x, y, w, h, script, vis)
    if rdy_member:
        pc(b)["props.enabled"] = tagb(rdy_member)
    return b


def embed(name, path, x, y, w, h, params=None, tagpath_from_view=True, vis=None):
    c = _base("ia.display.view", name, x, y, w, h, vis)
    c["props"] = {"path": path, "style": {"overflow": "hidden"}}
    if params:
        c["props"]["params"] = params
    if tagpath_from_view:
        pc(c)["props.params.tagPath"] = prop("view.params.tagPath")
    return c


def nav_tabs(tabs):
    """REQUIRED faceplate navigation: the shared Common/Nav_Tabs view.
    tabs: list of (tab, icon, tooltip); icon in Operator/Maintenance/Diagnostics/Alarms/Trends."""
    c = {"meta": {"name": "Nav_Tabs"}, "position": {"x": 0, "y": 62, "width": 92, "height": 458},
         "props": {"path": "PlantPAX/Faceplates/Common/Nav_Tabs", "style": {"overflow": "hidden"},
                   "params": {"tabs": [{"tab": t, "icon": i, "tooltip": tt} for t, i, tt in tabs]}},
         "propConfig": {"props.params.selectedTab": prop("view.custom.tab", bidir=True)},
         "type": "ia.display.view"}
    return c


def page(name, tab, children):
    """Faceplate page container at (92,62 568x436), visible when view.custom.tab == tab."""
    return {"meta": {"name": name}, "position": {"x": 92, "y": 62, "width": 568, "height": 436},
            "propConfig": {"meta.visible": expr('{view.custom.tab}="%s"' % tab)},
            "props": {"style": {"backgroundColor": C["page_bg"], "overflow": "hidden"}},
            "type": "ia.container.coord", "children": children}


def coord_root(children, bg=None):
    r = {"meta": {"name": "root"}, "props": {"style": {}}, "type": "ia.container.coord", "children": children}
    if bg:
        r["props"]["style"]["backgroundColor"] = bg
    return r


def new_view(root, width, height, custom=None, custom_bindings=None, params=None):
    """custom: {name: default}; custom_bindings: {name: binding dict}; params: {name: default} (inputs)."""
    params = params if params is not None else {"tagPath": ""}
    v = {"custom": dict(custom or {}), "params": params, "propConfig": {},
         "props": {"defaultSize": {"width": width, "height": height}}, "root": root}
    for k, b in (custom_bindings or {}).items():
        v["custom"].setdefault(k, 0)
        v["propConfig"]["custom." + k] = b
    for p in params:
        v["propConfig"]["params." + p] = {"paramDirection": "input", "persistent": True}
    return v


def alarm_custom_bindings(notify_member="Val_NotifyAll"):
    """Standard Notify -> Sev/Unack/SevColor/Blink set used by symbols and alarm rows."""
    return {
        "Notify": tagb(notify_member),
        "Sev": expr("floor({view.custom.Notify}/2)%8"),
        "Unack": expr("{view.custom.Notify}%2"),
        "SevColor": expr(SEV_COLOR_EXPR),
        "Blink": expr("if({view.custom.Unack}=1, floor(toMillis(now(500))/500)%2, 0)"),
    }


def open_faceplate_script(obj, w=660, h=520):
    return ("\ttp = self.view.params.tagPath\n"
            "\tsystem.perspective.openPopup('%s_' + tp, 'PlantPAX/Faceplates/%s_Faceplate', params={'tagPath': tp},\n"
            "\t    title='%s  ' + tp.split('/')[-1], position={'width': %d, 'height': %d}, showCloseIcon=True,\n"
            "\t    draggable=True, resizable=False, modal=False, viewPortBound=True)" % (obj, obj, obj, w, h))


# ---- tree utils ----
def find(node, name):
    if node.get("meta", {}).get("name") == name:
        return node
    for c in node.get("children", []):
        r = find(c, name)
        if r:
            return r
    return None


def walk(node):
    yield node
    for c in node.get("children", []):
        yield from walk(c)


# ---- files ----
def view_dir(rel):
    """rel like 'Symbols/GO_P_DIn' or 'Faceplates/P_DIn_Faceplate'."""
    return os.path.join(VIEWS, *rel.split("/"))


def load(rel_or_path):
    p = rel_or_path if rel_or_path.endswith(".json") else os.path.join(view_dir(rel_or_path), "view.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(rel_or_path, view):
    """Write sort_keys/indent 2 (Designer format), create resource.json if missing, re-validate."""
    if rel_or_path.endswith(".json"):
        p = rel_or_path
        d = os.path.dirname(p)
    else:
        d = view_dir(rel_or_path)
        p = os.path.join(d, "view.json")
    os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(view, f, indent=2, sort_keys=True, ensure_ascii=False)
    with open(p, encoding="utf-8") as f:
        json.load(f)
    if not os.path.exists(os.path.join(d, "resource.json")):
        new_resource(d)
    return p


def new_resource(d):
    res = {"scope": "G", "version": 1, "restricted": False, "overridable": True, "files": ["view.json"],
           "attributes": {"lastModification": {"actor": "admin", "timestamp": "2026-01-01T00:00:00Z"}}}
    with open(os.path.join(d, "resource.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
