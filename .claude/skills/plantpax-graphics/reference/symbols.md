# Symbol views (`views/PlantPAX/Symbols/`)

Reference implementations: `Symbols/GO_P_AIn` (label + value, 150×52), `GO_P_AIn_IndicatorM` (vertical
indicator with alarm bands, 74×254), `P_AIn_Bar` (bar + scale, 110×262), `P_AIn_Value` (72 px value tile).
Open the closest one and copy its structure before building a new symbol.

## Which symbols to build
- One Perspective view per distinct `GO_*` symbol in `<Obj> Graphics Library.xml` (`gfx_xml.py --list`).
- Skip `GO_VersionId_*` and annotation items. Skip `GO_*Trend*`/HistTrend unless asked; report them.
- Variants for other AOIs in the same library (e.g. `GO_P_AInAdv_*`, `GO_P_AInMulti_*` in the P_AIn
  library) belong to those objects: build them only when the user converts that AOI, and say so.
- Numbered near-duplicates (FTView sometimes suffixes `1`, `2`, `l`, `K`) collapse into one view, plus orientation variants.

## Structure
- Root `ia.container.coord`, background transparent, `defaultSize` = FTView group size (± a few px).
- `params.tagPath` (input, persistent).
- Root `events.dom.onClick` opens the faceplate:
  `view_helpers.open_faceplate_script("<Obj>")`, which gives popup id `<Obj>_<tagPath>`, 660×520, draggable, close icon, not modal.
- Root `meta.tooltip`: `{view.custom.Tag} + ": " + {view.custom.Desc}` when FTView had the `/*S:0 …*/` tooltip.

## Standard custom properties (bind each member once)

| custom | binding |
|---|---|
| Label, Tag, Desc, EU | `Cfg_Label`, `Cfg_Tag`, `Cfg_Desc`, `Cfg_EU` |
| Dec | `Cfg_PVDecPlcs` (if the AOI has a PV) |
| PV | `Val` (the main value; use the AOI's equivalent, e.g. `Sts_*` for discrete objects) |
| SrcQ, Fault | `SrcQ`, `Val_Fault` |
| Notify | `Val_NotifyAll` (whole object). Sub-alarms: `HiHi/Val_Notify`, … |
| Err, Maint, Inh, Subst | `Sts_Err`, `Sts_MaintByp`, `Sts_AlmInh`, `Sts_SubstPV` (whatever the AOI has) |
| Sev, Unack, SevColor, Blink | expressions from `view_helpers.alarm_custom_bindings()` |
| IndState | `if(({view.custom.Notify}=0 && {view.custom.Inh}),10,{view.custom.Notify})` (alarm indicator state, 10 = inhibited) |
| Exc | `if({view.custom.Fault}>=20,{view.custom.Fault},if(floor({view.custom.SrcQ}/8)%2=1,1,if(floor({view.custom.SrcQ}/16)%2=1,2,0)))` (exceptions indicator) |

## Standard elements (FTView name → Perspective)
- `godsAlarmPolygon`: full-size label, transparent background, 2–3 px solid border.
  - Visible when `{view.custom.Notify}>0`.
  - borderColor = `if({view.custom.Unack}=1 && {view.custom.Blink}=1,"#FFFFFF",{view.custom.SevColor})`.
- `msi_AlarmIndicator`: 20×20 label with a severity glyph ("!"), background = SevColor with the same blink.
  Shows the inhibited glyph when IndState=10 and is hidden at 0.
- `Image_MaintBypass`: 20×20 label, `#FFA500` background, text "M", visible on `{view.custom.Maint}`.
- `godsLabel`: label, `{view.custom.Label}`, 11 px, `#000000`.
- `godsData_Value`: value label, PV text `#0033CC`, bold. Text expression:
  `numberFormat({view.custom.PV}, substring("0.0000000",0,if({view.custom.Dec}=0,1,2+{view.custom.Dec})))`
- `godsData_EU`: label `{view.custom.EU}`, `#555555`, 11 px.
- `msi_Exceptions`: label keyed on `{view.custom.Exc}`. 0 = hidden; 1/2 = uncertain/bad-quality glyph with the
  SrcQ colors; ≥20 = fault codes. Copy the P_AIn mapping and extend it for the object's codes.
- Bars/indicators: copy `P_AIn_Bar` / `GO_P_AIn_IndicatorM` (fill height expression, limit markers from
  `Cfg_*Lim`, band colors from the palette, scale labels from `Val_PVEUMin`/`Val_PVEUMax`).

## Don'ts
- No FTView colors (map them, see SKILL.md). No bitmaps.
- No white "input-looking" boxes around read-only values.
- Don't hardcode instance paths inside a symbol. Everything goes through `params.tagPath`.
