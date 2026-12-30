"""Builders shared by PlantPAX *device* faceplates (motors, valves, ...): command buttons, command source,
interlock/permissive indicators, not-ready strip, diagnostics, alarms page, advanced rows, device symbols.

Extracted from the P_Motor build (2026-12-30) and used for P_ValveC / P_ValveSO. Import after view_helpers:
    from view_helpers import *
    from view_helpers import _base
    from device_helpers import *
Conventions: every view that uses these has custom.Sec (SEC_BINDING) and the custom props named in each docstring.
"""
import copy
from view_helpers import *
from view_helpers import _base


def SEC(code):
    return "try({view.custom.Sec.%s},false)" % code


CMDSRC_ICON = {4: "material/pan_tool", 8: "material/build", 16: "material/flash_on", 32: "material/memory",
               33: "material/lock", 34: "material/memory", 64: "material/person", 65: "material/lock",
               66: "material/person", 128: "material/block", 129: "material/block", 256: "material/call_received"}
COMM_MAP = {0: "Comm Good", 1: "Comm", 2: "Comm", 8: "Simulated", 9: "Loopback Test", 10: "Simulated",
            16: "Live - Off Spec", 17: "Simulated at Device", 18: "Maint Substitution", 19: "Shed - Last Good",
            20: "Shed - Replaced", 32: "Signal Failure", 33: "Channel Fault", 34: "Module/Comm Fault",
            35: "Invalid Config"}
# Not-ready reasons: (custom prop, UDT member, notice text, diagnostics text). Order = notice priority.
NRDY_ALL = [("NPrio", "Nrdy_PrioStop", "Operator or External priority 'Stop'", "Operator or External priority 'Stop' *"),
            ("NFail", "Nrdy_Fail", "Device Failure", "Device Failure *"),
            ("NPerm", "Nrdy_Perm", "Permissives Not OK", "Device Permissives Not OK"),
            ("NIntlk", "Nrdy_Intlk", "Interlocks Not OK", "Device Interlocks Not OK"),
            ("NIOFault", "Nrdy_IOFault", "I/O Fault", "I/O Fault *"),
            ("NOoS", "Nrdy_OoS", "Device Out of Service", "Device Out of Service"),
            ("NCfgErr", "Nrdy_CfgErr", "Configuration Error", "Configuration Error")]
DIAG_ORDER = ["NOoS", "NCfgErr", "NIntlk", "NPerm", "NIOFault", "NFail", "NPrio"]

ALARM_BORDER = ('"3px solid "+if(({view.custom.Unack}=1 && {view.custom.Blink}=1),'
                'if({view.custom.Sev}=0,"#C0C0C0","#FFFFFF"),{view.custom.SevColor})')
IND_BG = ('if({view.custom.IndState}=10,"#B0B0B0",if(({view.custom.Unack}=1 && {view.custom.Blink}=1),'
          'if({view.custom.Sev}=0,"#C0C0C0","#FFFFFF"),{view.custom.SevColor}))')


def tag_customs(names):
    return {k: tagb(v) for k, v in names.items()}


def nrdy(keys):
    """keys: subset of NRDY_ALL custom names the object has. Returns (tag map, notice-text expression)."""
    rows = [r for r in NRDY_ALL if r[0] in keys]
    tags = {k: m for k, m, _, _ in rows}
    e = '"Not Ready"'
    for k, _, t, _ in reversed(rows):
        e = 'if({view.custom.%s},"%s",%s)' % (k, t.replace('"', '\\"'), e)
    return tags, e


def status_strip(name, w, nrdy_expr, h=26):
    """Top strip: 'Ready', or the first not-ready reason on dark grey. Needs custom NotRdy."""
    c = label(name, "", 0, 0, w, h, size="12px", text_expr='if({view.custom.NotRdy},%s,"Ready")' % nrdy_expr,
              style={"paddingLeft": "14px", "borderBottom": "2px solid #555555"})
    pc(c)["props.style.backgroundColor"] = expr('if({view.custom.NotRdy},"#404040","transparent")')
    pc(c)["props.style.color"] = expr('if({view.custom.NotRdy},"#FFFFFF","#000000")')
    return c


def icon_btn(name, icon, x, y, script, tooltip, w=44, h=44, vis=None, enabled=None):
    b = button(name, "", x, y, w, h, script, vis=vis, enabled_expr=enabled, icon=icon, tooltip=tooltip)
    b["props"]["image"]["width"] = b["props"]["image"]["height"] = 28 if h >= 40 else 18
    return b


def cmd_icon(name, icon, x, y, cmd, rdy, tooltip, active_expr=None, code="OperateEquipment", vis=None):
    """Operator command (pulse <cmd>), enabled by custom <rdy> and the security code; white while active_expr."""
    b = icon_btn(name, icon, x, y, "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [True])" % cmd,
                 tooltip, vis=vis, enabled="{view.custom.%s} && %s" % (rdy, SEC(code)))
    if active_expr:
        pc(b)["props.style.backgroundColor"] = expr('if(%s,"#FFFFFF","#D8D8D8")' % active_expr)
        pc(b)["props.style.borderWidth"] = expr('if(%s,"2px","1px")' % active_expr)
    return b


def ip_button(name, kind, x, y, vis=None):
    """Interlock (I) / Permissive (P) indicator. Needs customs <k>OK, NB<k>, BypActive, Has<k>Obj (k=Intlk/Perm).
    Opens the <device>_Intlk / _Perm sibling tag's faceplate when Cfg_Has<k>Obj."""
    k = "Intlk" if kind == "I" else "Perm"
    st = ('if(!{view.custom.NB%s} || !({view.custom.%sOK} || {view.custom.BypActive}),3,'
          'if(!{view.custom.%sOK},2,if({view.custom.BypActive},1,0)))' % (k, k, k))
    tip = {"I": "Interlocks", "P": "Permissives"}[kind]
    b = button(name, kind, x, y, 44, 44, nav_obj_script("_" + k, k), vis=vis, tooltip="Display %s faceplate" % tip)
    b["props"]["style"].update({"borderRadius": "22px", "fontSize": "18px", "fontWeight": "bold", "padding": "0px",
                                "borderStyle": "solid", "borderWidth": "2px", "borderColor": "#404040"})
    pc(b)["props.enabled"] = expr("{view.custom.Has%sObj}" % k)
    pc(b)["props.style.backgroundColor"] = expr('switch(%s,0,"#D8D8D8",1,"#FFA500",2,"#000000",3,"#000000","#D8D8D8")' % st)
    pc(b)["props.style.color"] = expr('if(%s>=2,"#FFFFFF","#333333")' % st)
    pc(b)["meta.tooltip.text"] = expr('"%s: "+switch(%s,0,"OK",1,"OK (bypass active)",2,"Not OK - bypassed",3,"NOT OK","")'
                                      '+if({view.custom.Has%sObj},"  (click for faceplate)","")' % (tip, st, k))
    return b


def badge(name, text, x, y, color, vis, size=16, tip=None, fg=None):
    st = {"backgroundColor": color, "border": "1px solid #404040", "boxSizing": "border-box", "lineHeight": "%dpx" % (size - 2)}
    if fg:
        st["color"] = fg
    c = label(name, text, x, y, size, size, vis=vis, bold=True, align="center", size="11px", style=st)
    if tip:
        c["meta"]["tooltip"] = {"enabled": True, "text": tip}
    return c


def comm_label(name, x, y, w, only_abnormal=True):
    """Communication status (SrcQ_IO). Needs custom SrcQIO."""
    c = label(name, "", x, y, w, 26, vis="{view.custom.SrcQIO}>=8" if only_abnormal else None, size="12px",
              style={"paddingLeft": "6px"})
    b = tagb("SrcQ_IO")
    map_transform(b, COMM_MAP, "Comm ?")
    pc(c)["props.text"] = b
    pc(c)["props.style.backgroundColor"] = expr('if({view.custom.SrcQIO}>=32,"#000000",if({view.custom.SrcQIO}>=16,"#404040","#E4E4E4"))')
    pc(c)["props.style.color"] = expr('if({view.custom.SrcQIO}>=16,"#FFFFFF","#000000")')
    return c


def cmdsrc_script():
    return ("\tcp = self.view.params.tagPath + '/CmdSrc'\n"
            "\tsystem.perspective.openPopup('P_CmdSrc_' + cp, 'PlantPAX/Faceplates/P_CmdSrc_Faceplate',\n"
            "\t    params={'tagPath': cp, 'title': self.view.custom.Tag + ' ' + self.view.custom.Desc},\n"
            "\t    title=cp.split(']')[-1], position={'width': 420, 'height': 330}, showCloseIcon=True,\n"
            "\t    draggable=True, resizable=False, modal=False)")


def cmdsrc_button(name, x, y, w, h, small=False):
    """Command source display/button (CmdSrc/Sts_eSrc) opening P_CmdSrc_Faceplate. Needs customs Tag, Desc."""
    b = button(name, "", x, y, w, h, cmdsrc_script(), tooltip="Show Command Source faceplate")
    b["props"]["style"].update({"backgroundColor": "#D8D8D8", "borderColor": "#999999", "borderStyle": "solid",
                                "borderWidth": "1px", "justifyContent": "flex-start", "fontSize": "12px"})
    b["props"]["image"] = {"icon": {"path": "material/person", "color": "#333333"}, "width": 22, "height": 22}
    if not small:
        tb = tagb("CmdSrc/Sts_eSrc")
        map_transform(tb, CMDSRC_MAP, "?")
        pc(b)["props.text"] = tb
    ib = tagb("CmdSrc/Sts_eSrc")
    map_transform(ib, CMDSRC_ICON, "material/help_outline")
    pc(b)["props.image.icon.path"] = ib
    return b


def bypass_toggle(x, y):
    """'Bypass Enabled' No/Yes (MCmd_Bypass / MCmd_Check). Needs customs Bypass, MRdyBypass, MRdyCheck."""
    tg = _base("ia.input.toggle-switch", "tgl_Bypass", x + 186, y, 54, 30)
    tg["props"] = {"label": {"text": ""}}
    tg["propConfig"] = {
        "props.enabled": expr("(({view.custom.Bypass} && {view.custom.MRdyCheck}) || (!{view.custom.Bypass} && {view.custom.MRdyBypass})) && " + SEC("BypassInterlocks")),
        "props.selected": dict(expr("{view.custom.Bypass}"), onChange={"enabled": None, "script":
            "\tif origin != 'Browser':\n\t\treturn\n"
            "\tcmd = 'MCmd_Bypass' if currentValue.value else 'MCmd_Check'\n"
            "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/' + cmd], [True])"})}
    return [label("tgl_Label1", "Bypass Enabled", x, y, 150, 30), label("tgl_OffText1", "No", x + 152, y, 30, 30, align="right"),
            tg, label("tgl_OnText1", "Yes", x + 244, y, 40, 30),
            badge("Image_MaintBypass2", "M", x + 288, y + 7, "#FFA500", "{view.custom.Bypass}",
                  tip="Bypassable interlocks and permissives are bypassed")]


def ls_checkboxes(y):
    """Use Closed/Open limit switch (Cfg_UseClosedLS/UseOpenLS), visible when the valve has it; 'M' when not used.
    Needs customs HasClosedLS, UseClosedLS, HasOpenLS, UseOpenLS."""
    out = []
    for i, (n, t) in enumerate((("Closed", "Use Valve Closed limit switch for failure checking"),
                                ("Open", "Use Valve Open limit switch for failure checking"))):
        c = checkbox("cb_Use%sLS" % n, t, 40, y + i * 36, 420, vis="{view.custom.Has%sLS}" % n, member="Cfg_Use%sLS" % n)
        pc(c)["props.enabled"] = expr(SEC("BypassFeedback"))
        out += [c, badge("Image_MaintBypass%s" % n, "M", 18, y + 5 + i * 36, "#FFA500",
                         "{view.custom.Has%sLS} && !{view.custom.Use%sLS}" % (n, n), tip="Limit switch not used (maintenance bypass)")]
    return out


def diag_page_items(keys, extra_errs):
    """Diagnostics: not-ready reasons (keys), reset footnote/button, comm status, configuration errors.
    extra_errs: [(custom, text)]. Needs customs NotRdy, RdyReset, SrcQIO, keys, and each err custom."""
    items = [label("HeaderText_NotReadyReasons", "Device Not Ready Reasons", 20, 12, 300, 22, bold=True),
             icon_btn("Reset_Button", "material/restart_alt", 510, 8,
                      "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/OCmd_Reset'], [True])", "Reset device",
                      enabled="{view.custom.RdyReset} && {view.custom.NotRdy} && " + SEC("OperateEquipment"))]
    txt = {r[0]: r[3] for r in NRDY_ALL}
    for i, k in enumerate([k for k in DIAG_ORDER if k in keys]):
        y = 44 + i * 30
        dot = label("dot_" + k, "", 24, y + 5, 14, 14, style={"borderRadius": "7px", "border": "1px solid #404040",
                                                              "boxSizing": "border-box"})
        pc(dot)["props.style.backgroundColor"] = expr('if({view.custom.%s},"#000000","transparent")' % k)
        t = label("TextCaption_" + k, txt[k], 46, y, 400, 24)
        pc(t)["props.style.color"] = expr('if({view.custom.%s},"#000000","#9A9A9A")' % k)
        pc(t)["props.style.fontWeight"] = expr('if({view.custom.%s},"bold","normal")' % k)
        items += [dot, t]
    items += [label("GO_FootnoteText_ResetRequired", "* A reset is required to clear this condition", 20, 260, 400, 20,
                    size="11px", color="#555555"),
              label("lblComm", "Communication Status", 20, 300, 300, 22, bold=True),
              comm_label("msi_CommStatus1", 20, 328, 300, only_abnormal=False),
              label("lblCfgErr", "Configuration Errors", 330, 300, 230, 22, bold=True)]
    for i, (k, t) in enumerate(extra_errs):
        items.append(label("e_" + k, t, 330, 328 + i * 24, 230, 22, vis="{view.custom.%s}" % k))
    items.append(label("e_None", "None", 330, 328, 230, 22, color="#555555",
                       vis="!(" + " || ".join("{view.custom.%s}" % k for k, _ in extra_errs) + ")"))
    return items


def alarm_notices(alarms, x, y, w=262):
    out = []
    for i, (fld, txt) in enumerate(alarms):
        e = embed("GO_AlarmNotify" + fld, "PlantPAX/Faceplates/Common/AlarmNotice", x, y + i * 30, w, 26,
                  tagpath_from_view=False)
        pc(e)["props.params.tagPath"] = expr('{view.params.tagPath}+"/%s"' % fld)
        pc(e)["props.params.text"] = expr('"%s"' % txt)
        out.append(e)
    return out


def reset_ack_button(name, x, y, w=230):
    return button(name, "Ack and Reset All Alarms", x, y, w, 34,
                  "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/OCmd_ResetAckAll'],[True])",
                  enabled_expr="{view.custom.RdyResetAck} && " + SEC("AlarmAck"))


def alarms_page_items(alarms):
    items = [label("lblAlmTitle", "Alarms", 20, 12, 400, 22, bold=True)]
    for i, (fld, txt) in enumerate(alarms):
        e = embed("GO_AlarmDisplay" + fld, "PlantPAX/Faceplates/Common/AlarmRow", 4, 44 + i * 44, 560, 32,
                  tagpath_from_view=False)
        pc(e)["props.params.tagPath"] = expr('{view.params.tagPath}+"/%s"' % fld)
        pc(e)["props.params.text"] = expr('"%s"' % txt)
        pc(e)["props.params.name"] = expr('"%s"' % txt)
        items.append(e)
    items.append(reset_ack_button("ResetAckAll2", 14, 380))
    return items


def faceplate_header(version_text, badcfg_expr):
    """Header copied from P_DIn_Faceplate (minus the Substitute icon). Needs customs Tag, Desc, LogixTag, Inh, Maint."""
    src = load("Faceplates/P_DIn_Faceplate")
    hdr = [copy.deepcopy(find(src["root"], n)) for n in ("HdrBg", "TagDesc", "LogixTag", "Group_BadCfg", "ImageAlmInh",
                                                          "Image_MaintBypass", "GO_VersionIdentifier")]
    hdr[3]["propConfig"]["meta.visible"] = expr(badcfg_expr)
    hdr[6]["props"]["text"] = version_text
    return hdr, copy.deepcopy(src["propConfig"]["custom.LogixTag"])


def adv_open_script(obj, w=456, h=470):
    return ("\ttp = self.view.params.tagPath\n"
            "\tsystem.perspective.openPopup('%s_Adv_' + tp, 'PlantPAX/Faceplates/%s_Advanced', params={'tagPath': tp},\n"
            "\t    title=tp.split(']')[-1] + ' - Advanced', position={'width': %d, 'height': %d}, showCloseIcon=True,\n"
            "\t    draggable=True, resizable=False, modal=False)" % (obj, obj, w, h))


def adv_tab_buttons():
    srca = load("Faceplates/P_DIn_Advanced")
    return [copy.deepcopy(find(srca["root"], n)) for n in ("tabAdvMaint", "tabEngineering", "tabHMI")]


def pg_vis(page, sub=None, subvar="sub"):
    return "{view.custom.page}=%d" % page + ("" if sub is None else " && {view.custom.%s}=%d" % (subvar, sub))


def sub_pager(name, page, n, x=360, y=52, subvar="sub"):
    out = []
    for i in range(1, n + 1):
        b = button("%s%d" % (name, i), str(i), x + (i - 1) * 40, y, 36, 28, "\tself.view.custom.%s = %d" % (subvar, i),
                   vis="{view.custom.page}=%d" % page)
        pc(b)["props.style.backgroundColor"] = expr('if({view.custom.%s}=%d,"#FFFFFF","#D8D8D8")' % (subvar, i))
        out.append(b)
    return out


def num_row(name, text, member, y, vis, code, err=None, fmt="0.##", x_in=330):
    out = [label("l_" + name, text, 16, y, x_in - 26, 30, vis=vis, size="12px", style={"whiteSpace": "normal"}),
           num(name, member, x_in, y, 100, 28, vis=vis, fmt=fmt, enabled_expr=SEC(code))]
    if err:
        pc(out[1])["props.style.borderColor"] = expr('if(%s,"#FF66FF","#999999")' % err)
        out[1]["props"]["style"].update({"borderStyle": "solid", "borderWidth": "2px"})
    return out


def cb_row(name, text, member, y, vis, code):
    c = checkbox(name, text, 16, y, 420, vis=vis, member=member, h=28)
    pc(c)["props.enabled"] = expr(SEC(code))
    return c


def radio_pair(prefix, title, member, y, vis, code, opts):
    """FTView radio buttons (setToOne/setToZero). opts: [(caption, bool)]. Needs custom <prefix> bound to member."""
    out = [label("t_" + prefix, title, 16, y, 420, 22, vis=vis, bold=True)] if title else []
    for i, (txt, val) in enumerate(opts):
        sc = "\tsystem.tag.writeBlocking([self.view.params.tagPath + '/%s'], [%s])" % (member, "True" if val else "False")
        b = button("rb_%s_%d" % (prefix, int(val)), txt, 30 + i * 150, y + (26 if title else 0), 140, 30, sc, vis=vis,
                   enabled_expr=SEC(code))
        on = '{view.custom.%s}=%s' % (prefix, "true" if val else "false")
        pc(b)["props.style.backgroundColor"] = expr('if(%s,"#FFFFFF","#D8D8D8")' % on)
        pc(b)["props.style.fontWeight"] = expr('if(%s,"bold","normal")' % on)
        out.append(b)
    return out


def hmi_rows(y0, vis, nav_checks):
    """HMI tab: Desc/Label/Tag (DeviceConfigHMI), Area (ConfigSecurity), then nav checkboxes [(name,text,member)]."""
    rows = [label("l_Desc", "Description:", 16, y0, 100, 26, vis=vis),
            text_field("s_Desc", "Cfg_Desc", 120, y0, 316, 26, vis=vis),
            label("l_Label", "Label:", 16, y0 + 32, 100, 26, vis=vis),
            text_field("s_Label", "Cfg_Label", 120, y0 + 32, 200, 26, vis=vis),
            label("l_Tag", "Tag:", 16, y0 + 64, 100, 26, vis=vis),
            text_field("s_Tag", "Cfg_Tag", 120, y0 + 64, 200, 26, vis=vis),
            label("l_Area", "Area name for security:", 16, y0 + 96, 160, 26, vis=vis),
            text_field("s_Area", "Cfg_Area", 180, y0 + 96, 140, 26, vis=vis)]
    for r in rows:
        if r["type"] == "ia.input.text-field":
            pc(r)["props.enabled"] = expr(SEC("ConfigSecurity" if r["meta"]["name"] == "s_Area" else "DeviceConfigHMI"))
    for i, (n, t, m) in enumerate(nav_checks):
        rows.append(cb_row(n, t, m, y0 + 136 + i * 32, vis, "DeviceConfigHMI"))
    return rows


# ---------------------------------------------------------------- device symbols
def symbol_click(obj, quick_size=(300, 232)):
    """Symbol click: faceplate, or the Quick display per param quick (FTView #122)."""
    return ("\ttp = self.view.params.tagPath\n"
            "\tmode = self.view.params.quick\n"
            "\tquick = mode == 2 or (mode == 1 and plantpax.security.level(self.session.props.auth.user.roles) < 2)\n"
            "\tif quick:\n"
            "\t\tsystem.perspective.openPopup('%s_Quick_' + tp, 'PlantPAX/Faceplates/%s_Quick', params={'tagPath': tp},\n"
            "\t\t    title=tp.split('/')[-1], position={'width': %d, 'height': %d}, showCloseIcon=True,\n"
            "\t\t    draggable=True, resizable=False, modal=False, viewPortBound=True)\n"
            "\telse:\n"
            "\t\tsystem.perspective.openPopup('%s_' + tp, 'PlantPAX/Faceplates/%s_Faceplate', params={'tagPath': tp},\n"
            "\t\t    title='%s  ' + tp.split('/')[-1], position={'width': 660, 'height': 520}, showCloseIcon=True,\n"
            "\t\t    draggable=True, resizable=False, modal=False, viewPortBound=True)"
            % (obj, obj, quick_size[0], quick_size[1], obj, obj, obj))


def quick_open_faceplate(obj):
    return ("\ttp = self.view.params.tagPath\n"
            "\tsystem.perspective.closePopup('%s_Quick_' + tp)\n"
            "\tsystem.perspective.openPopup('%s_' + tp, 'PlantPAX/Faceplates/%s_Faceplate', params={'tagPath': tp},\n"
            "\t    title='%s  ' + tp.split('/')[-1], position={'width': 660, 'height': 520}, showCloseIcon=True,\n"
            "\t    draggable=True, resizable=False, modal=False, viewPortBound=True)" % (obj, obj, obj, obj))


def symbol_customs(extra=None):
    cb = alarm_custom_bindings()
    cb.update(tag_customs({"Tag": "Cfg_Tag", "Desc": "Cfg_Desc", "Label": "Cfg_Label", "Inh": "Sts_AlmInh",
                           "Maint": "Sts_MaintByp", "NotRdy": "Sts_NotRdy", "Err": "Sts_Err", "ValSts": "Val_Sts",
                           "SrcQ": "SrcQ", "OoS": "Sts_OoS", "CmdSrcNormal": "CmdSrc/Sts_Normal"}))
    cb["IndState"] = expr("if(({view.custom.Notify}=0 && {view.custom.Inh}),10,{view.custom.Notify})")
    cb["Exc"] = expr("if({view.custom.Err},4,if(getBit({view.custom.SrcQ},5)=1,3,if(getBit({view.custom.SrcQ},4)=1,2,"
                     "if(getBit({view.custom.SrcQ},3)=1,1,0))))")
    cb["CsExc"] = expr("if({view.custom.OoS},2,if({view.custom.CmdSrcNormal},0,1))")
    cb.update(extra or {})
    return cb


def svg(name, x, y, w, h, vb, elements):
    """ia.shapes.svg. A fill/stroke paint of '{view.custom.X}' is bound to that custom property."""
    c = _base("ia.shapes.svg", name, x, y, w, h)
    c["props"] = {"viewBox": vb, "preserveAspectRatio": "xMidYMid meet", "elements": elements,
                  "style": {"pointerEvents": "none"}}
    for i, e in enumerate(elements):
        for part in ("fill", "stroke"):
            p = e.get(part, {}).get("paint", "")
            if p.startswith("{view.custom."):
                e[part]["paint"] = "#9A9A9A"
                pc(c)["props.elements[%d].%s.paint" % (i, part)] = expr(p)
    return c


def S(type_, fill="{view.custom.Body}", **kw):
    e = {"type": type_, "stroke": {"paint": "#333333", "width": 2}, "fill": {"paint": fill}}
    e.update(kw)
    return e


def device_symbol_kids(W, H, state_expr, art_svg, label_y, status_y, exc_x=20, right_x=None):
    """Common symbol furniture: alarm border, alarm indicator, state text, art, label, exception and
    command-source indicators, not-ready and maintenance badges."""
    right_x = right_x if right_x is not None else W - 42
    kids = [
        label("godsAlarmPolygon", "", 0, 0, W, H, vis="{view.custom.Notify}>0", style={"boxSizing": "border-box"}),
        label("msi_AlarmIndicator", "", 2, 2, 18, 18, vis="{view.custom.IndState}>0", bold=True, align="center", size="11px",
              text_expr='if({view.custom.IndState}=0,"",if({view.custom.IndState}=10,"I","!"))',
              style={"border": "1px solid #404040", "boxSizing": "border-box"}),
        label("MSI_Status", "", 22, status_y, W - 44, 16, align="center", size="11px", color="#555555", text_expr=state_expr),
        art_svg,
        label("godsLabel", "", 0, label_y, W, 16, align="center", size="11px", text_expr="{view.custom.Label}"),
        label("msi_Exceptions", "", exc_x, 24, 16, 16, vis="{view.custom.Exc}>0", bold=True, align="center", size="10px",
              text_expr='switch({view.custom.Exc},4,"!",3,"X",2,"?",1,"T","")',
              style={"border": "1px solid #404040", "boxSizing": "border-box"}),
        label("msi_CmdSrcExceptions", "", exc_x, 44, 16, 16, vis="{view.custom.CsExc}>0", bold=True, align="center", size="10px",
              text_expr='if({view.custom.CsExc}=2,"O","C")',
              style={"border": "1px solid #404040", "boxSizing": "border-box", "backgroundColor": "#D8D8D8"}),
        badge("Image_NotReady", "N", right_x, 24, "#333333", "{view.custom.NotRdy}", tip="Not ready", fg="#FFFFFF"),
        badge("Image_MaintBypass", "M", right_x, 44, "#FFA500", "{view.custom.Maint}", tip="Maintenance bypass active"),
    ]
    pc(kids[0])["props.style.border"] = expr(ALARM_BORDER)
    pc(kids[1])["props.style.backgroundColor"] = expr(IND_BG)
    exc = kids[5]
    pc(exc)["props.style.backgroundColor"] = expr('switch({view.custom.Exc},4,"#FF66FF",3,"#E040E0",2,"#FFF3B0",1,"#80C0FF","transparent")')
    exc["meta"]["tooltip"] = {"enabled": True}
    pc(exc)["meta.tooltip.text"] = expr('switch({view.custom.Exc},4,"Invalid configuration",3,"Bad I/O quality",2,"Uncertain I/O quality",1,"I/O in test / simulated","")')
    kids[6]["meta"]["tooltip"] = {"enabled": True}
    pc(kids[6])["meta.tooltip.text"] = expr('if({view.custom.CsExc}=2,"Out of service","Command source not normal")')
    return kids


def symbol_root(kids, click_script):
    root = coord_root(kids)
    root["meta"]["tooltip"] = {"enabled": True}
    root["propConfig"] = {"meta.tooltip.text": expr('{view.custom.Tag}+": "+{view.custom.Desc}')}
    root["props"]["style"]["cursor"] = "pointer"
    root["events"] = {"dom": {"onClick": {"config": {"script": click_script}, "scope": "G", "type": "script"}}}
    return root
