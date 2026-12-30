# Faceplates (`views/PlantPAX/Faceplates/`)

Reference implementation: `Faceplates/P_AIn_Faceplate` (+ `P_AIn_Advanced`, `P_AIn_AlarmRow`,
`P_AIn_AlarmNotice`, `Common/Nav_Tabs`, `Common/Nav_TabButton`, `Common/Sub_PV`). Load P_AIn_Faceplate
and copy its frame (header, footer, Nav_Tabs embed, page containers, view custom bindings) as the starting
point for a new object, then replace the page contents.

## Frame (660×520, coord root, background `#E4E4E4`)

| Component | Position | Notes |
|---|---|---|
| `HdrBg` | 0,0 660×62 | label, bg `#F4F4F4`, `borderBottom: 1px solid #404040` |
| `TagDesc` | 10,6 440×26 | `{view.custom.Tag}+" - "+{view.custom.Desc}`, 17 px bold |
| `LogixTag` | 10,34 440×20 | `"Logix Tag:  "+{view.custom.LogixTag}`, 12 px |
| Status icons | right side of the header, 30×30 | `Group_BadCfg` (`#FF66FF`, any `Err_*`), `ImageAlmInh`, `Image_MaintBypass` (`#FFA500` "M"), `Image_Subst` (`#80C0FF` "S"); each visible on its flag |
| **`Nav_Tabs`** | 0,62 92×458 | see below (required) |
| `Page_<Tab>` | 92,62 568×436 | one coord container per tab, bg `#E4E4E4`, visible `{view.custom.tab}="<Tab>"` |
| `GO_VersionIdentifier` | 0,498 660×22 | footer, bg `#F4F4F4`, `borderTop`, `#555555` 10 px, text from the FTView version object |

View: `params.tagPath`; `custom.tab` default `"Home"`; `custom.mpage` default 1 (maintenance paging);
one `custom.*` tag binding per member used (see symbols.md table, plus page-specific members).

## Navigation: always `Common/Nav_Tabs` (required)
- Embed with `view_helpers.nav_tabs([...])`. That gives `ia.display.view`, path `PlantPAX/Faceplates/Common/Nav_Tabs`,
  0,62 92×458, and `props.params.selectedTab` bound **bidirectionally** to `view.custom.tab`.
- `params.tabs` = list of `{tab, icon, tooltip}` for the tabs this object actually has, in FTView order. P_AIn:
  `("Home","Operator","Home - Operator"), ("Maintenance","Maintenance","Maintenance"), ("Diagnostics","Diagnostics","Diagnostics"), ("Alarms","Alarms","Alarms")`.
- Available icons (`Nav_TabButton` `custom.icons`): Operator, Maintenance, Diagnostics, Alarms, Trends.
  If a new tab type needs an icon, add an SVG path (48×48 viewBox) to `Nav_TabButton`'s `custom.icons`.
  Never make a new nav view.
- Clicking sends page-scoped message `PlantPAX_NavTabSelect` with a per-instance `navId`, so several faceplates on one page don't interfere. Don't change this.
- **Never** convert the FTView tab buttons (`GroupTabButtons`, `GO_TabButton*`, `TabButton_*`).

## Home / Operator page
Convert the FTView `TabPage_Home*` content: PV display (value label + EU), bar/indicator (reuse the
object's symbol view embedded, or copy its elements), alarm notices (`<Obj>_AlarmNotice` embeds with
`params.tagPath = view.params.tagPath + "/HiHi"` etc. and a text), and command buttons (cmd_button with ready bits).

## Maintenance page
- Paging with `custom.mpage`: buttons `TabPagePrev` ◀, `TabPage1`, `TabPage2`, …, `TabPageNext` ▶ at the
  bottom right (40×30, y 396). Selected page bg `#FFFFFF` bold, others `#D8D8D8`. Prev/Next clamp to 1..N.
  Each page's components use `meta.visible = {view.custom.mpage}=n`.
- A common footer view (like `Common/Sub_PV`: substitute PV, 549×100 at 10,292) appears on every page when
  the object has that feature. Keep page content above y≈288 in that case.
- Center content horizontally in the 568 px page. Threshold/deadband layout:
  label column 150, threshold 110, deadband 110, 10 px gaps → block x = 89; headers "Threshold"/"Deadband"
  bold at y 8, units caption `"(" + {view.custom.EU} + ")"` `#555555` under Threshold; rows 30 px apart from y 50.
- A single shared value (e.g. one deadband for a high/low pair) goes vertically centered between the rows it serves.
- **Advanced button**: top-left of every maintenance page, `btnAdvanced` 8,6 40×40, icon `material/tune`,
  tooltip "Advanced Properties". onClick:
  ```python
  tp = self.view.params.tagPath
  system.perspective.openPopup('<Obj>_Adv_' + tp, 'PlantPAX/Faceplates/<Obj>_Advanced',
      params={'tagPath': tp}, title=tp.split(']')[-1] + ' - Advanced',
      showCloseIcon=True, draggable=True, resizable=False, modal=False)
  ```

## Diagnostics page
- Communication status: SrcQ color square (map transform with `view_helpers.SRCQ_COLORS`) plus status text
  (1 Normal, 10 Simulated, 16 Uncertain, 18 Substitute PV in use, 19 Input device disabled, 32 Input Fail,
  34 Bad Quality, 35 Configuration Error; extend per AOI).
- Values are **read-only labels without white background or border** (`value_label`), with an EU label beside them.
- Labels that depend on mode switch text and value, e.g. `if({view.custom.Sim},"Simulation PV:","Scaled PV from input:")`
  with value `if({view.custom.Sim},{view.custom.SimPV},{view.custom.InpPV})`.
- Configuration errors: one `#FF66FF` banner per `Err_*` (visible on it) plus "No configuration errors" when none.

## Alarms page
- One alarm row per P_Alarm sub-object, stacked 44 px apart from y 44, "Ack and Reset All" button at the
  bottom (`OCmd_ResetAckAll`, enabled by `ORdy_ResetAckAll` / `custom.RdyResetAck`).
- Row view: embed **`Common/AlarmRow`** (560×32, params `tagPath` = `<instance>/<Alm>`, `name`, `text`). It only uses
  P_Alarm members plus `<parent>/Cfg_Has<folder>Alm`, so it works for any object whose alarm folder name matches
  its `Cfg_Has…Alm` flag. Home-page notices use **`Common/AlarmNotice`** (params `tagPath`, `text`).
  (Both P_AIn and P_DIn use these. The old `P_AIn_AlarmRow`/`P_AIn_AlarmNotice` views are unused.)
- Row behavior to preserve:
  - Ack (`OCmd_Ack`/`ORdy_Ack`), Reset, Shelve/Unshelve, Enable/Disable (`MCmd_Enable`/`MCmd_Disable` with the `MRdy_` bits).
  - A not-configured alarm (`Cfg_Exists` false) shows **Enable**, which writes `<parent>/Cfg_Has<Alm>Alm = True`.
  - Inactive rows (not configured or disabled): bg `#D0D0D0`, text `#9A9A9A`, status icons at 0.45 opacity,
    Ack/Reset/Shelve disabled. Only Enable/Disable stays active.
- Clicking the alarm name opens **`Faceplates/P_Alarm_Faceplate`** (spec p.69–70). It has:
  - Home: state banner, status, indicators, Ack, Reset, Shelve, Unshelve;
  - Maintenance: Test Alarm, Disable toggle, Severity entry and slider;
  - Advanced (`P_Alarm_Advanced`): Engineering checkboxes and timers, plus HMI `Cfg_Cond`.
- Rows and notices also show the returned-to-normal, unacknowledged state (`Notify > 0`, white border).
- **Threshold and gate names** on Maintenance pages must open `P_Gate_Faceplate` on `<instance>/<Alm>Gate`
  (P_AIn: HiHiGate/HiGate/LoGate/LoLoGate/FailGate; P_DIn: TgtDisagreeGate).

## Single-page sub-object faceplates (e.g. P_Gate)
FTView faceplates with no tabs (P_Gate, opened from a parent's maintenance page) are built as a popup without
Nav_Tabs: the P_AIn header (HdrBg/TagDesc/LogixTag/bad-config icon) and version footer, body scaled ~1.25× from
the FTView coordinates. Params `tagPath` (the sub-object folder, e.g. `<P_DIn>/TgtDisagreeGate`) and `title`
(parent Tag + Desc, passed by the caller). The parent's clickable element gets `cursor: pointer`, a tooltip and a
small `material/open_in_new` icon. Reference: `Faceplates/P_Gate_Faceplate`.

## Advanced popup (`<Obj>_Advanced`, about 456×420, coord root bg `#E0E0E0`)
- From the `<Obj>-Advanced.xml` export. Each FTView advanced tab is one page, switched by icon buttons at the top
  left (44×40, selected `#FFFFFF`, others `#C8C8C8`), with `custom.page`.
- Config entries bind bidirectionally to `Cfg_*`. `Cfg_No*` flags are shown inverted with `inverted_checkbox`
  (needs a `custom.<X>` bound to the member). Mutually exclusive booleans → `ia.input.radio-group` with
  `false`/`true` values. Strings (Desc/Label/Tag/Area) → text fields.

## Common elements to reuse
`Common/Nav_Tabs`, `Common/Nav_TabButton`, `Common/AlarmRow`, `Common/AlarmNotice`,
`Common/Sub_PV` (analog substitute PV: numeric entry + EU), `Common/Sub_PVDiscrete` (discrete substitute PV:
`Cfg_0StText`/`Cfg_1StText` either side of a toggle on `MSet_SubstPV`, enabled only while `Sts_SubstPV`).

## Discrete objects (P_DIn pattern)
- State text everywhere is `if(<bool>,{view.custom.Txt1},{view.custom.Txt0})` from `Cfg_1StText`/`Cfg_0StText`.
- Target disagree (`Sts_TgtDisagree`, or `Sts != Inp_Target`) is shown as white text on black, as in FTView.
- The FTView SAMA diagram (Current Value ≠ Target → Gate → Result) becomes labels and 1–2 px line labels;
  the gate box has no navigation (there is no P_Gate faceplate), so gate timing goes in the Advanced popup.
- FTView toggles for booleans (`tgl_*`) → `ia.input.toggle-switch` with the 0/1 state texts as side labels. Before creating a new sub-view, check `Faceplates/Common/`.

## Spec-driven frame features (all faceplates)
- `Nav_Tabs` bindings: `badCfgTabs`, `maintTabs`, `alarmNotify` (see `view_helpers.nav_tabs`).
- Trends tab (analog inputs): `view_helpers.trend_chart` + `history_binding` + `trend_nav_buttons`, page
  `Page_Trends`. Small Home trend `HomeTrend` (live, 10 min).
- `NavButton_More` uses `MORE_SCRIPT` and is visible on `Cfg_HasMoreObj`.
- Advanced button: show a `!` badge for errors in the Advanced settings (P_AIn: `Err_Raw`/`Err_EU`/`Err_Filt`).
- P_AIn threshold names (`l_HiHi`…`l_Fail`) are clickable and open P_Gate on `<Alm>Gate`. A `!` badge shows on
  `<Alm>Gate/Sts_Err`.
- P_DIn_Advanced follows the manual's three tabs:
  - Advanced Maintenance: diagram with Debounce;
  - Engineering: Allow Substitute PV;
  - HMI Configuration.

  Timing lives only in P_Gate.
