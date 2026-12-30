---
name: plantpax-graphics
description: Convert a Rockwell PlantPAX object (P_AIn, P_DIn, P_Motor, P_ValveSO, ...) from FactoryTalk View SE graphics into Ignition Perspective, and test the result against Rockwell's display-elements manual (PROCES-RM014). Builds the symbol views, faceplate, advanced popup, OPC UDT + instance import JSON and an overview test screen. Use when the user provides FactoryTalk View XML exports (or .gfx/.ggfx files), asks to create a PlantPAX symbol, faceplate, advanced popup or UDT for a P_* AOI, or asks to test/check PlantPAX faceplates against the Rockwell spec.
---

# PlantPAX graphics → Ignition Perspective

Ignition 8.3 gateway, data dir `C:\Program Files\Inductive Automation\Ignition2\data` (a git repo).
Project: `projects/PlantPAX/com.inductiveautomation.perspective/views/PlantPAX/`. The P_AIn object is the
finished reference implementation: when unsure how something should look or bind, open the P_AIn view
that does the same thing and copy its pattern.

Reference guides (read the ones you need, when you need them):
- `reference/ftview-mapping.md`: FTView element/animation/expression → Perspective. Read before converting anything.
- `reference/symbols.md`: symbol views (`Symbols/`).
- `reference/faceplates.md`: faceplate, maintenance/diagnostics/alarms pages, advanced popup.
- `reference/tags-udt.md`: OPC UDT import format and AOI member semantics (Rdy/Cmd/Sts, Notify, SrcQ).
- `reference/rockwell-spec.md`: how to test views against the Rockwell manual (PROCES-RM014), with per-object checklists.
- `reference/lessons.md`: the user's UI preferences and known gotchas. **Always read this.**

Scripts (standard library only, run with `python` from the data dir):
- `scripts/gfx_xml.py`: summarize an FTView XML export. Never read the raw XML into context, the files are about 1 MB.
- `scripts/view_helpers.py`: builders for view.json (labels, entries, buttons, Nav_Tabs, pages, palette, save).
- `scripts/build_udt_import.py`: dragged OPC folder → Designer import JSON (UDT + instances).
- XML exports for the **whole library** are in `For_Claude/PlantPAX XML files/` (faceplates, advanced, quick,
  graphics libraries). Look there first before asking the user for an export.
- `scripts/device_helpers.py`: device faceplate builders (commands, command source, I/P indicators, not-ready strip,
  diagnostics/alarms pages, advanced rows, radio pairs, device symbols). Use for motors, valves and other devices.
- `scripts/view_outline.py`: compact outline of a built view (components, positions, bindings, click scripts) for the spec check.

## Inputs (ask for anything missing before starting)
1. **Object name**, e.g. `P_DIn`.
2. **XML exports** in `For_Claude/` or a subfolder like `For_Claude/<Obj>/`, made with FTView Studio → Tools → Graphics Import/Export Wizard → export to XML:
   - `(RA-BAS) <Obj> Graphics Library.xml` (symbols, `GO_*` global objects);
   - `(RA-BAS) <Obj>-Faceplate.xml`;
   - `(RA-BAS) <Obj>-Advanced.xml` (or similar name), if the object has one.
   Prefixes and names vary: the P_DIn library was `(RA-FRAME) P_DIn Graphics Library.xml` and its advanced
   export was `P_DInAdv-Advanced.xml` (the P_DInAdv variant). Glob for `*<Obj>*.xml` rather than assuming names.
   If an export is for a variant (`<Obj>Adv`), build only what the plain object's members support (check them
   against the UDT) and list what was dropped.
   If the user gives only binary `.gfx`/`.ggfx`, ask for the XML export instead: the binaries hold no usable geometry.
3. **One AOI instance dragged into the tag browser**: from the OPC browser (device `PlantPAX_PLC`) into the
   `[default]` provider root. `build_udt_import.py` reads it from disk.
4. **Demo instance names**, the AOI tag names in the PLC to create UDT instances for.
5. Optional: screenshots in `For_Claude/Screenshots/<Obj>/`, used only to confirm the layout.
6. **The Rockwell manual** `For_Claude/proces-rm014_-en-p.pdf` (PROCES-RM014, library v4.0). It's the spec for
   behaviour. Read the object's section **before** building (see `reference/rockwell-spec.md`) so the first build
   already has every link and indication the manual lists.

## Workflow
1. **Survey the exports**
   - `python .claude/skills/plantpax-graphics/scripts/gfx_xml.py "<file>.xml" --list` shows the GO_* globals and their parameters.
   - `--members` gives every `#102.Member` referenced, which is the checklist for the UDT.
   - `--group <GO_name>` outlines one global (geometry is relative to the group). Add `--json <scratchpad>/x.json` to drive a build script.
   - On the faceplate export, `--tree` shows the page and group structure (tab pages, alarm notices and so on).
2. **Tags**
   - Run `build_udt_import.py --obj <Obj> --sample <dragged folder> --instances A,B,...`. It writes `For_Claude/<Obj>_tags_import.json`.
   - Tell the user to import it in Designer: Tag Browser → `[default]` root → Import → Overwrite. Then delete the raw dragged-in folder.
   - Check every `--members` entry exists in the UDT. Members of other variants (e.g. P_AInAdv only) may legitimately be missing; list them.
3. **Symbols**: follow `reference/symbols.md`. One view per distinct `GO_*` symbol in `Symbols/`.
4. **Faceplate**: follow `reference/faceplates.md`. `Faceplates/<Obj>_Faceplate`, always with `Common/Nav_Tabs`.
5. **Advanced popup**: `Faceplates/<Obj>_Advanced`, opened from the Maintenance tab's top-left button.
6. **Alarm rows and other sub-views** as the faceplate needs them (reuse Common/ views first).
7. **Overview test screen**: `Overview/<Obj>_Overview`, coord root about 800×470, background `#C8C8C8`.
   Place each new symbol, embedded with `params.tagPath = "[default]PlantPAX_Demo/<instance>"`, plus a small
   caption label naming each. Copy the pattern of `Overview/AIn_Overview`.
8. **Validate**: every written view.json goes through `json.load`; every `{1}/Member` used exists in the UDT import.
9. **Spec check**: run the procedure in `reference/rockwell-spec.md` against the manual pages for the object.
   Every numbered callout must be either implemented or listed for the user as a gap or question.
10. **Report and deploy instructions** (below). Then append anything new you learned to `reference/lessons.md`.

## Shared conventions
- Every view has `params.tagPath` (input) holding the UDT instance path, e.g. `[default]PlantPAX_Demo/LIT_101`.
- Tag bindings are **indirect** on `{view.params.tagPath}` with flat member names, e.g. `tagPath "{1}/Cfg_EU"`.
  P_Alarm/P_Gate sub-objects are folders: `{1}/HiHi/Val_Notify`. Use `view_helpers.tagb()`.
- Bind each tag once to a view `custom.*` property, then use `{view.custom.X}` in expressions.
- Build views with a Python script in the scratchpad that imports `view_helpers.py`. Save with
  `view_helpers.save()`, which writes the Designer format (sort_keys, indent 2), validates, and adds `resource.json`.
  When editing an existing view, load it, change only what's needed, and save.
- Names: keep FTView names where they exist (`GO_<Obj>`, `godsLabel`, `msi_AlarmIndicator`). Views are
  `Symbols/GO_<Obj>…`, `Faceplates/<Obj>_Faceplate`, `Faceplates/<Obj>_Advanced`, `Faceplates/<Obj>_<Part>`.

## Color scheme: from the P_AIn Perspective views, never from FTView
Map every FTView color to the closest role below (also in `view_helpers.C`). Don't introduce new hex values.

| Role | Hex | Role | Hex |
|---|---|---|---|
| Faceplate page bg | `#E4E4E4` | Severity Low (Rockwell magenta) | `#916AAD` |
| Header / footer strip | `#F4F4F4` | Severity Medium | `#F5E11B` |
| Advanced popup bg | `#E0E0E0` | Severity High | `#EC8629` |
| Nav tab strip | `#B9B9B9` | Severity Urgent | `#E22028` |
| Nav tab icon | `#505050` | No severity / outline | `#404040` |
| Text | `#000000` | SrcQ Good | `#7FD17F` |
| Caption / units text | `#555555` | SrcQ Test/Sim/Substitute | `#80C0FF` |
| Faint / inactive text | `#9A9A9A` | SrcQ Uncertain | `#FFF3B0` |
| Inactive row bg | `#D0D0D0` | SrcQ Disabled | `#B0B0B0` |
| Icon glyph | `#333333` | SrcQ Bad / config error | `#E040E0` |
| Button border | `#999999` | Config-error banner | `#FF66FF` |
| Pager/tab button off | `#D8D8D8` / `#C8C8C8` | Maint bypass icon | `#FFA500` |
| Pager/tab button on | `#FFFFFF` | Shelved icon | `#80C0FF` |
| PV value text (bold) | `#0033CC` | Suppressed icon | `#C8A8FF` |
| Accent text | `#0070C0` | Disabled icon | `#B0B0B0` |
| Bar fill | `#4A86C5` | Bar limit bands | `#F2C200` `#FFAB73` `#D6D6D6` `#B8B8B8` |
| Overview bg | `#C8C8C8` | | |

Severity colors are **Rockwell's** (PROCES-RM014 Table 31 / FTView): Low magenta `#916AAD`, Medium `#F5E11B`,
High `#EC8629`, Urgent `#E22028` (user decision 2026-12-30). **Returned to normal, unacknowledged (Notify = 1) is
white**, blinking white/silver (`view_helpers.SEV_COLOR_EXPR` / `BLINK_COLOR_EXPR`). Also,
`navy`/`silver` blink pairs map to the severity color plus the `custom.Blink` toggle.
If the user may have restyled P_AIn, re-check first by listing the hex colors in the P_AIn views
(grep `"#[0-9A-Fa-f]{6}"` under `Symbols/` and `Faceplates/`) and update this table and `view_helpers.C`.

## Security (roles)
Every writable control is gated by role, the way FTView gates it with `CurrentUserHasCode({Security\<code>})`.
- Roles: `Operator` < `Maintenance` < `Engineer` < `Administrator` (tiered). Demo users: `oper`, `main`, `eng`.
- The code-to-role table lives in the project script `projects/PlantPAX/ignition/script-python/plantpax/security/code.py`
  (`LEVEL_FOR_CODE`). Change roles there, not in views.
- In views: `view_helpers.secure(view_rel, {component_name: code})` adds `view.custom.Sec` and ANDs
  `try({view.custom.Sec.<code>},false)` into each control's `props.enabled`. Take the code for each control from the
  FTView XML (`grep Security\\ <export>`). Navigation (tabs, pagers, popups, trend buttons) stays open.
- Login/Logout and the current user are in the `Overview/Navigation` dock. Not logged in = view only.

## Write access (check first)
The project view folders are often **read-only for the user account**: after a Designer save the gateway
(running as SYSTEM) rewrites files and folders with `BUILTIN\Users: ReadAndExecute`. Before building, test
with `python -c "open(r'<views>/Symbols/_w','w')"` (then delete). If it fails:
- Build into a staging tree `For_Claude/<Obj>_views/PlantPAX/...` (override `save` in the build script to
  `vh.save(os.path.join(STAGE, *rel.split('/'), 'view.json'), view)`).
- Ask the user to grant access once from an **admin** PowerShell:
  `icacls "C:\Program Files\Inductive Automation\Ignition2\data\projects\PlantPAX" /grant "<DOMAIN\user>:(OI)(CI)M" /T`
  (`whoami` gives the account name), then copy the staged tree into `views/`.
- Existing views edited in the Designer can't be modified on disk until then either.

## Deploy (tell the user every time)
- Views edited on disk are not live. **New** views (new folders) only appeared after a **gateway restart**
  (`Restart-Service Ignition2`, admin); a project scan plus Designer restart was not enough on P_DIn. Say so up front.
  Edits to existing views: project scan (or restart), then
  Designer → **File → Update Project**. They must **not save in Designer before updating**, or the Designer overwrites these edits.
- Tags are never edited on disk. They are delivered as the import JSON in `For_Claude/`, which is gitignored.
- Don't run git commands unless the user asks. Don't commit unless asked.
- Development environment: no production data or credentials. Never read the gitignored `api-token` files.

## Linked faceplates: ask, don't bury
Buttons that open **another object's** faceplate (`Display ($#2.<Sub>.HMI_Lib$) $#2.<Sub>.HMI_Type$-Faceplate`, e.g. the
P_DIn gate box → P_Gate) are part of the object, not FTView-only features. Before building, list every such
target and **ask the user** whether to build it (and to export its XML). Never just note it under "left out".
Build a linked faceplate as `Faceplates/<Sub>_Faceplate` opened on `<instance>/<SubFolder>`.
`NavToFaceplate #106 #107` buttons (devices: Interlock, Permissive, Overload, Restart Inhibit, Run Time) open a
**sibling tag** `<instance>_Intlk` etc. Wire them with `view_helpers.nav_obj_script()` (opens `<HMI_Type>_Faceplate`)
and ask the user to drag those tags in too: they don't come with the device instance.

## Done checklist
- [ ] Import JSON written, member coverage checked
- [ ] Symbol view(s) in `Symbols/`
- [ ] `<Obj>_Faceplate` with `Common/Nav_Tabs`, all tabs the object has
- [ ] `<Obj>_Advanced` popup (if the object has advanced config)
- [ ] Alarm rows and other sub-views
- [ ] `Overview/<Obj>_Overview` test screen
- [ ] All JSON validated
- [ ] Spec check against PROCES-RM014 done: every callout implemented, or reported as a gap/question
- [ ] Summary to the user: what was built, what wasn't (FTView-only features), deploy steps
- [ ] `reference/lessons.md` updated with anything new
