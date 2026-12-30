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
    "sev_low": "#916AAD", "sev_med": "#F5E11B", "sev_high": "#EC8629", "sev_urgent": "#E22028",
    "q_good": "#7FD17F", "q_test": "#80C0FF", "q_uncertain": "#FFF3B0", "q_disabled": "#B0B0B0",
    "q_bad": "#E040E0", "cfg_err": "#FF66FF", "maint": "#FFA500", "shelved": "#80C0FF",
    "suppressed": "#C8A8FF", "disabled": "#B0B0B0", "bar": "#4A86C5",
}
# Low = Rockwell magenta (user decision 2026-12-30). Notify=1 (returned to normal, unacked) = white.
SEV_COLOR_EXPR = ('switch({view.custom.Sev},1,"#916AAD",2,"#F5E11B",3,"#EC8629",4,"#E22028",'
                  'if({view.custom.Notify}=1,"#FFFFFF","#404040"))')
# Blink partner for the alarm border/indicator: white, or silver while returned-to-normal (FTView white/silver).
BLINK_COLOR_EXPR = ('if({view.custom.Unack}=1 && {view.custom.Blink}=1,'
                    'if({view.custom.Sev}=0,"#C0C0C0","#FFFFFF"),{view.custom.SevColor})')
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
    tabs: list of (tab, icon, tooltip); icon in Operator/Maintenance/Diagnostics/Alarms/Trends.
    Tab order per Rockwell: Home, Maintenance, Trends, Diagnostics, Alarms.
    After creating, bind (spec p.25/28/38):
      props.params.badCfgTabs  = expr: comma list of tabs holding an invalid setting (shows "!")
      props.params.maintTabs   = expr: comma list of tabs holding a maintenance bypass (shows "M")
      props.params.alarmNotify = expr: {view.custom.Notify} (Alarms tab icon outline = severity, blinks)
      props.params.notRdyTabs  = expr: tabs showing the "N" not-ready badge (FTView Sts_NotRdy, usually "Diagnostics")
      props.params.inhTabs     = expr: tabs showing the "I" alarm-inhibit badge (FTView Sts_AlmInh, usually "Alarms")"""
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


# ---- spec-driven builders (added after the PROCES-RM014 spec check) ----

def gate_script(folder):
    return ("\tgp = self.view.params.tagPath + '/%s'\n"
            "\ttitle = self.view.custom.Tag + ' ' + self.view.custom.Desc\n"
            "\tsystem.perspective.openPopup('P_Gate_' + gp, 'PlantPAX/Faceplates/P_Gate_Faceplate',\n"
            "\t    params={'tagPath': gp, 'title': title}, title=gp.split(']')[-1],\n"
            "\t    position={'width': 520, 'height': 480}, showCloseIcon=True, draggable=True, resizable=False, modal=False)" % folder)

# Spec p.33 item 8: navigate to <tag>_More, faceplate chosen by its HMI_Type.
MORE_SCRIPT = (
    "\tmp = self.view.params.tagPath + '_More'\n"
    "\tq = system.tag.readBlocking([mp + '/HMI_Type'])[0]\n"
    "\tif not (q.quality.isGood() and q.value):\n"
    "\t\tsystem.perspective.print('More-info object not found: ' + mp)\n"
    "\t\treturn\n"
    "\tt = str(q.value)\n"
    "\tsystem.perspective.openPopup('More_' + mp, 'PlantPAX/Faceplates/%s_Faceplate' % t, params={'tagPath': mp},\n"
    "\t    title=t + ' ' + mp.split('/')[-1], showCloseIcon=True, draggable=True, resizable=False, modal=False)")

HIST_CODE = (
    "\t# Query only while the tab is visible.\n"
    "\tif value['tab'] != '%s':\n\t\treturn []\n"
    "\ttp = value['tp']\n"
    "\ttry:\n"
    "\t\tend = system.date.now() if not value['end'] else system.date.fromMillis(long(value['end']))\n"
    "\t\tstart = system.date.addMinutes(end, -int(value['win']))\n"
    "\t\tds = system.tag.queryTagHistory(paths=[tp + '/Val'], startDate=start, endDate=end, returnSize=300,\n"
    "\t\t    aggregationMode='LastValue', returnFormat='Wide', ignoreBadQuality=True)\n"
    "\texcept:\n\t\treturn []\n"
    "\trows = []\n"
    "\tfor r in range(ds.getRowCount()):\n"
    "\t\trows.append({'time': ds.getValueAt(r, 0).getTime(), 'PV': ds.getValueAt(r, 1),\n"
    "\t\t    'HiHi': value['hh'], 'Hi': value['h'], 'Lo': value['l'], 'LoLo': value['ll']})\n"
    "\treturn rows")

def history_binding(live, minutes, active_tab):
    struct = {"tp": "{view.params.tagPath}", "tick": "now(5000)", "tab": "{view.custom.tab}",
              "end": "0" if live else "{view.custom.trendEnd}",
              "win": str(minutes) if minutes else "{view.custom.trendMin}",
              "hh": "{view.custom.HiHiLim}", "h": "{view.custom.HiLim}", "l": "{view.custom.LoLim}", "ll": "{view.custom.LoLoLim}"}
    return {"binding": {"type": "expr-struct", "config": {"struct": struct, "waitOnAll": True},
                        "transforms": [{"type": "script", "code": HIST_CODE % active_tab}]}}

def trend_chart(name, x, y, w, h, data_ref, small):
    c = _base("ia.chart.timeseries", name, x, y, w, h)
    cols = [{"key": "PV", "color": C["pv"]}, {"key": "HiHi", "color": "#404040"}, {"key": "Hi", "color": "#9A9A9A"},
            {"key": "Lo", "color": "#9A9A9A"}, {"key": "LoLo", "color": "#404040"}]
    c["props"] = {
        "enablePanZoom": False,
        "series": [{"name": "PV", "data": []}],
        "plots": [{"relativeWeight": 1, "markers": [],
                   "axes": [{"name": "PV", "min": "", "max": "", "alignment": "left", "width": 40 if small else 60}],
                   "trends": [{"type": "line", "series": "PV", "axis": "PV", "visible": True, "breakLine": True,
                               "interpolation": "curveLinear", "columns": cols}]}],
        "legend": {"visible": not small, "position": "bottom", "style": {"classes": ""}},
        "timeRange": {"visible": not small, "dateFormat": "M-D-YYYY", "timeFormat": "h:mm:ss"},
        "style": {"backgroundColor": "#FFFFFF", "border": "1px solid #999999"}}
    pc(c)["props.series[0].data"] = expr(data_ref)
    pc(c)["props.plots[0].axes[0].min"] = expr("{view.custom.EUMin}")
    pc(c)["props.plots[0].axes[0].max"] = expr("{view.custom.EUMax}")
    return c

BUFFER_MIN = 60  # oldest data reachable from the faceplate trend

def trend_nav_buttons(y):
    now = "system.date.toMillis(system.date.now())"
    end = "(self.view.custom.trendEnd or %s)" % now
    acts = [
        ("TrendOldest", "material/first_page", "Oldest data (%d min buffer)" % BUFFER_MIN,
         "\tself.view.custom.trendEnd = %s - (%d - self.view.custom.trendMin) * 60000" % (now, BUFFER_MIN)),
        ("TrendBack2", "material/fast_rewind", "Back 2 minutes", "\tself.view.custom.trendEnd = %s - 120000" % end),
        ("TrendBack1", "material/chevron_left", "Back 1 minute", "\tself.view.custom.trendEnd = %s - 60000" % end),
        ("TrendScroll", "material/play_arrow", "Scroll new data (live)", "\tself.view.custom.trendEnd = 0"),
        ("TrendFwd1", "material/chevron_right", "Forward 1 minute",
         "\te = %s + 60000\n\tself.view.custom.trendEnd = 0 if e >= %s else e" % (end, now)),
        ("TrendFwd2", "material/fast_forward", "Forward 2 minutes",
         "\te = %s + 120000\n\tself.view.custom.trendEnd = 0 if e >= %s else e" % (end, now)),
        ("TrendNewest", "material/last_page", "Most current data", "\tself.view.custom.trendEnd = %s" % now)]
    out = []
    x0 = 568 // 2 - (7 * 44) // 2
    for i, (n, ic, tip, sc) in enumerate(acts):
        b = button(n, "", x0 + i * 44, y, 40, 36, sc, icon=ic, tooltip=tip)
        out.append(b)
    pc(out[3])["props.style.backgroundColor"] = expr('if({view.custom.trendEnd}=0,"#FFFFFF","#D8D8D8")')
    return out


# ---- role security (FTView Security\<code> -> project script plantpax.security) ----
SEC_BINDING = {"binding": {"type": "expr", "config": {"expression": "{session.props.auth.user.roles}"},
                           "transforms": [{"type": "script", "code": "\treturn plantpax.security.perms(value)"}]}}

def secure(rel, mapping):
    v = load(rel)
    v["custom"]["Sec"] = {}
    v["propConfig"]["custom.Sec"] = SEC_BINDING
    done = set()
    for n in walk(v["root"]):
        name = n.get("meta", {}).get("name")
        if name not in mapping:
            continue
        code = mapping[name]
        cond = code if code.startswith("(") or code.startswith("if(") else "try({view.custom.Sec.%s},false)" % code
        cur = n.get("propConfig", {}).get("props.enabled")
        if cur and cur["binding"]["type"] == "expr":
            e = cur["binding"]["config"]["expression"]
            if "view.custom.Sec." not in e:
                cur["binding"]["config"]["expression"] = "(%s) && %s" % (e, cond)
        elif cur:  # tag/property binding -> move into a custom prop
            key = "En_" + name
            v["custom"][key] = False
            v["propConfig"]["custom." + key] = cur
            pc(n)["props.enabled"] = expr("{view.custom.%s} && %s" % (key, cond))
        else:
            pc(n)["props.enabled"] = expr(cond)
        done.add(name)
    missing = set(mapping) - done
    save(rel, v)
    print(rel, "secured", len(done), "missing" if missing else "", sorted(missing) if missing else "")



# ---- device (motor/valve) helpers, added with P_Motor ----
def nav_obj_script(suffix, kind):
    """Open the faceplate of a linked object tag <device><suffix> (e.g. '_Intlk', '_Perm', '_Ovld', '_ResInh',
    '_RunTime'): FTView 'NavToFaceplate #106 #107'. The faceplate is chosen by the object's HMI_Type, so the link
    starts working as soon as PlantPAX/Faceplates/<HMI_Type>_Faceplate exists."""
    return ("\tmp = self.view.params.tagPath + '%s'\n"
            "\tq = system.tag.readBlocking([mp + '/HMI_Type'])[0]\n"
            "\tif not (q.quality.isGood() and q.value):\n"
            "\t\tsystem.perspective.print('%s object not found: ' + mp)\n"
            "\t\treturn\n"
            "\tt = str(q.value)\n"
            "\tsystem.perspective.openPopup('%s_' + mp, 'PlantPAX/Faceplates/%%s_Faceplate' %% t, params={'tagPath': mp},\n"
            "\t    title=t + ' ' + mp.split('/')[-1], showCloseIcon=True, draggable=True, resizable=False, modal=False)"
            % (suffix, kind, kind))

# P_CmdSrc Sts_eSrc -> caption (FTView msi_CmdSrc states)
CMDSRC_MAP = {0: "Logic Not In Use", 4: "Hand", 8: "Maintenance", 16: "Override", 32: "Program",
              33: "Program (locked)", 34: "Program", 64: "Operator", 65: "Operator (locked)", 66: "Operator",
              128: "Maintenance Out of Service", 129: "Logic Out of Service", 256: "External"}

def momentary_events(member):
    """FTView 'setToOneOnPressZeroOnRelease' (e.g. OCmd_Jog): dom events for an ia.input.button.
    Assign to component['events'] (replaces onActionPerformed)."""
    on = ("\tif not self.props.enabled:\n\t\treturn\n"
          "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [True])" % member)
    off = "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [False])" % member
    ev = lambda sc: {"config": {"script": sc}, "scope": "G", "type": "script"}
    return {"dom": {"onMouseDown": ev(on), "onTouchStart": ev(on), "onMouseUp": ev(off),
                    "onMouseLeave": ev(off), "onTouchEnd": ev(off)}}
