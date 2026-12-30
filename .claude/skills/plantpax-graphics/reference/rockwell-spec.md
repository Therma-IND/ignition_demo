# Testing against the Rockwell spec (PROCES-RM014)

Rockwell's *Library of Process Objects: Display Elements* manual, version 4.0, is the reference for how the symbols,
faceplates and popups must **behave**. The file is `For_Claude/proces-rm014_-en-p.pdf` (publication
PROCES-RM014F-EN-P, April 2023). The FTView XML shows what the screens look like; the manual shows what each
element is for and what clicking it must do. For library 5.x the manual is PROCES-RM200. Ask the user which
version their PLC runs before relying on version-specific details: our exports say "4.10-06".

The visual style is the user's choice (P_AIn palette, `Common/Nav_Tabs`). Report it as a deviation only where the
manual's behaviour or meaning is lost: for example a click that does nothing, an indication that never shows, or a
color that conveys the wrong severity.

## How to read the manual
- The PDF is about 18 MB and 650 pages. Never read it whole.
  - Text: `pdftotext -layout For_Claude/proces-rm014_-en-p.pdf <scratchpad>/rm014.txt`, then grep for the section.
    The text loses the figures and icons.
  - Pages as images: the Read tool can't render PDFs here (no pdftoppm). PyMuPDF is installed, so use
    `import fitz; fitz.open(pdf)[p-1].get_pixmap(dpi=90).save(...)` and Read the PNG.
  - Printed page number = PDF page number in Ch.1–3, but **not everywhere**: in Ch.5 (Motors) the PDF page is printed + 2
    (printed 247 = PDF 249). Find the page by text: `[p for p in range(len(d)) if 'Table 171' in d[p].get_text()]`.
- Where things are:
  - **Common rules:** Ch.1, p.19–41.
    - p.22: symbol attributes.
    - p.23–28: indicators.
    - p.32–38: faceplate tabs and advanced properties.
    - p.40: global-object parameters.
  - **Ch.2:** P_Gate p.43–44, P_Alarm p.66–70, P_CmdSrc p.71–75.
  - **Ch.3:** I/O objects.
    - Common display elements p.91–93; P_AIn p.94–100; P_AInAdv p.101–109; P_AIChan p.110.
    - P_DIn p.135–140; P_DInAdv p.141.
  - **Ch.5 Motors** (printed pages): common motor Operator/Maintenance/Trends tabs p.247–249; P_Motor p.250–257.
  - P_Intlk p.45, P_IntlkAdv p.53, P_Perm p.58 (Ch.2).
  - **Ch.6 Valves** (printed): common valve tabs p.411–412; P_ValveC p.413–; P_ValveSO p.460–; P_ValveStats p.469.
    Text: rm014.txt lines ~14069 (common), 14114 (ValveC), 15743 (ValveSO).
  - **Other objects:** take the page from the table of contents (txt lines 65–750).
- Controller behaviour (what the AOI does with a member) is in **PROCES-RM013**, which we don't have. When the
  question is "which member does the AOI actually use", ask the user to test on the PLC. Don't guess.

## Spec-check procedure (run after building, and whenever asked to test)
1. Get each view's structure:
   - `python .claude/skills/plantpax-graphics/scripts/view_outline.py <view dir>` prints components, positions,
     bindings and click scripts.
   - `--members <views root>` lists the `{1}/Member`s each view uses.
2. Render the manual pages for the object (sections listed above) and read each numbered callout table.
3. For every callout, find the component that implements it and check three things:
   - **Present:** the element exists on the right tab or page.
   - **Behaviour:** clicking it opens or writes what the manual says. Entries are enabled only when the matching
     `MRdy_`/`ORdy_` bit (or the FTView enable expression) allows it.
   - **Indication:** colors and visibility follow the right member (severity, SrcQ, Sts_*).
4. Cross-check against the FTView faceplate XML. Every `Display ...` command in the export is a link that must
   exist. List them with:
   `python -c "import re;t=open(f,encoding='utf-8',errors='replace').read();print(set(re.findall(r'Display [^\"<&]{0,160}',t)))"`
5. Report each gap as: element / spec says / ours does / proposed fix. Ask the user before changing anything that
   is a design choice. Missing faceplates need their XML export first (see "Linked faceplates" in SKILL.md).
6. Append new findings to `lessons.md`, and new general rules to the checklist below.

## Checklist: common to every object

### Symbols (p.22–28)
- [ ] A touch area over the whole symbol opens the faceplate.
- [ ] Tooltip = `Cfg_Tag: Cfg_Desc`, on **every** symbol variant.
- [ ] The alarm border is visible when `Val_NotifyAll > 0`, colored by severity, and blinks while unacknowledged.
- [ ] Notify = 1 (returned to normal, unacknowledged) shows a **white** border that blinks.
- [ ] The alarm indicator symbol (left of the label) changes with severity. Alarm inhibit (suppressed/bypassed)
      shows when Notify = 0 and `Sts_AlmInh`.
- [ ] The maintenance bypass indicator (right of the label) shows when `Sts_MaintByp`, e.g. Substitute PV active.
- [ ] Status/quality indicator, by exception:
  - invalid configuration (`Sts_Err`);
  - bad quality;
  - degraded (uncertain / test / sim / substituted);
  - not ready;
  - disabled.
- [ ] The label shows `Cfg_Label`; analog values show EU.
- [ ] Command source indicator: non-analog devices only (motors, valves). Not P_AIn or P_DIn.

### Severity colors (p.66, P_Alarm Table 31)
Urgent = red, High = orange, Medium = yellow, **Low = magenta**, return to normal unacknowledged = white.
Severity ranges are 1–250 Low, 251–500 Medium, 501–750 High, 751–1000 Urgent.
`Val_Notify`: Sev = floor(N/2), Unack = N mod 2.

### Faceplate frame (p.32–38, p.67)
- [ ] Opens on the Operator (Home) tab.
- [ ] Tabs in the order Home, Maintenance, Trends, Diagnostics, Alarms. A tab is present only if the object has it.
- Help button: **omitted** (user decision 2026-12-30). Don't build it or report it as a gap.
- [ ] Reset & Acknowledge All button, enabled from `ORdy_ResetAckAll`.
- [ ] The **Invalid Configuration** indicator appears **next to the tab** that holds the bad setting, and again at
      the setting itself.
- [ ] The **Maintenance bypass** indicator appears next to the tab holding the bypass, and at the bypassed item.
- [ ] The **Alarms tab icon outline** takes the active alarm's severity color and blinks when acknowledgement or
      reset is needed.
- [ ] Home shows the active alarm in the top banner with a severity-colored border that blinks.
- [ ] The "More information" button is visible only if `Cfg_HasMoreObj`. It opens the faceplate of the object
      `<tag>_More`, using its `HMI_Type`. It does not switch tabs.
- [ ] Permissive/interlock indicators become buttons when `Cfg_HasPermObj`/`Cfg_HasIntlkObj` (devices only).

### Security per control
- [ ] Every writable control is gated with `view_helpers.secure()` using the FTView code for that control.
      Unauthenticated users can view but not change anything.

### Maintenance tab (p.34)
- [ ] An Advanced Properties button sits top-left.
- [ ] Page identifiers appear at the bottom when there are several pages.
- [ ] Substitute PV:
  - The switch can be used only when allowed: the FTView enable expression is
    `(Sts_SubstPV and MRdy_InpPV) or (not Sts_SubstPV and MRdy_SubstPV)`.
  - The value entry is enabled only while `Sts_SubstPV`.

### Advanced Properties (p.35)
- [ ] Tabs as the object defines them: Advanced Maintenance, Engineering, HMI Configuration, and Diagnostics/Faults
      where present.
- [ ] HMI Configuration fields:
  - Description (shown in the faceplate title bar);
  - Label (shown on the symbol);
  - Tag (shown on the faceplate and tooltip; hovering shows the Logix tag path);
  - Area name for security.

### Alarms (P_Alarm, p.66–70)
- [ ] One entry per configured alarm.
- [ ] The alarm-name border blinks while acknowledgement or reset is required.
- [ ] Ack is enabled only when acknowledgement is required (`ORdy_Ack`).
- [ ] **Clicking the alarm name opens the P_Alarm faceplate** (FTView `Display $#2.#102.HMI_Type$-Faceplate`):
  - **Operator:** alarm status, Input/Disabled/Shelved/Suppressed indicators, Ack, Reset, Shelve, Unshelve.
  - **Maintenance:** **Test Alarm** (`MCmd_Test`), **Disable** toggle, **Severity** entry (1–1000) with a
    colored scale.
  - **Advanced Engineering:** `Cfg_Exists`, `Cfg_AckReqd`, `Cfg_ResetReqd`, `Cfg_AllowShelve`,
    `Cfg_AllowDisable`, `Cfg_AlmMinOnT`, `Cfg_MaxShelfT`.
  - **Advanced HMI:** `Cfg_Cond` (alarm condition text).

### Gates (P_Gate, p.43–44)
- [ ] P_Gate has no symbol. It opens from the parent's faceplate (FTView
      `Display $#2.#102Gate.HMI_Type$-Faceplate`, with tag `<obj>.<Alarm>Gate`).
- [ ] Editable fields: `Cfg_GateCond` text, `Cfg_InpCond` text (also shown on the parent's Maintenance tab),
      `Cfg_GateDly`, `Cfg_OnDly`, `Cfg_OffDly`.
- [ ] Indicators: Input value, Gate input (Pass/Block), Output status.
- [ ] Gate members are duplicated on the parent (`Cfg_<Alm>GateDly`, `Cfg_<Alm>OnDly`, `Cfg_<Alm>OffDly`, and
      P_DIn's `Cfg_TgtDisagree*`). Which set the AOI uses must be tested by the user (RM013).

## Checklist: P_AIn (p.94–100)
- **Home:**
  - [ ] Bar graph: HH/LL ranges dark gray and H/L ranges medium gray, each **changing to its alarm's severity
        color** when exceeded.
  - [ ] Threshold markers HH/H/L/LL take the alarm color when exceeded.
  - [ ] PV is shown as an arrow and as a number.
  - [ ] PV trend to the left of the bar.
  - [ ] Clear capture min/max button.
- **Maintenance:**
  - [ ] Page 1: Threshold + Deadband for HiHi/Hi/Lo/LoLo, in EU.
  - [ ] Page 2: PV Fail threshold max/min, in raw units, plus deadband.
  - [ ] **Each threshold name is a button that opens P_Gate on `<obj>/<Alm>Gate`** (HiHiGate, HiGate, LoGate,
        LoLoGate, FailGate).
  - [ ] Use Substitute PV, as in the common rules.
- **Advanced:**
  - [ ] Opens on Engineering: raw/EU min/max, units, Allow Substitute PV, PV Source and Quality (radio), filter
        time constant.
  - [ ] HMI Configuration: common fields, decimal places, Enable nav to channel object (`<tag>_Chan`), Enable
        more-info nav.
- **Diagnostics:**
  - [ ] Raw input, and "Scaled PV from input".
  - [ ] **The raw input is a button that opens the P_AIChan faceplate on `<tag>_Chan`** when `Cfg_HasChanObj`.
- **Trends tab:**
  - [ ] PV % with HH/H/L/LL lines.
  - [ ] Navigation: oldest, −2 min, −1 min, scroll, +1 min, +2 min, newest.
- **Alarms:** Fail, HiHi, Hi, Lo, LoLo, following the P_Alarm rules.

## Checklist: P_DIn (p.135–140)
- **Symbols:** GO_P_DIn (with label) and GO_P_DIn1 (without label). The others are from the graphics library.
- **Home:**
  - [ ] Current PV and Target PV as state text (`Cfg_0StText` / `Cfg_1StText`).
- **Maintenance:**
  - [ ] Current Value ≠ Target.
  - [ ] **The gate condition is a button that opens P_Gate** on `<obj>/TgtDisagreeGate`.
  - [ ] Target status (agree/disagree).
  - [ ] Use Substitute PV, plus a choice of which PV state (0/1 text) to substitute.
- **Advanced:** three tabs.
  - [ ] **Advanced Maintenance:** a diagram with PV from input → Substitute PV switch → **Debounce time** entry →
        Current vs Target → Gate → Target status.
  - [ ] **Engineering:** Allow selection of Substitute PV.
  - [ ] **HMI Configuration:** common fields, 0/1 state text, "Display state text in normal state"
        (`Cfg_NormTextVis`), Enable more-info nav.
- **Alarms:** I/O Fault, Target Disagree, following the P_Alarm rules.

## Checklist: P_Motor (printed p.247–257)
Exports: `(RA-BAS) P_Motor-Faceplate/-Advanced/-Quick.xml`, `(RA-BAS) P_Motor Graphics Library.xml` (17 device
symbols), `(RA-FRAME) P_Motor Graphics Library.xml` (GO_P_Motor status bar).
- [ ] Home (Table 171): motor state (`Val_Sts` captions from the export), Stop / Start (pulse `OCmd_*`, enabled by
      `ORdy_*`, highlighted while `Sts_Stopped` / `Sts_Running`), Jog visible on `Cfg_HasJog` and **momentary**
      (`OCmd_Jog` true on press, false on release), command source (`CmdSrc/Sts_eSrc`) opening P_CmdSrc.
- [ ] Home top strip: "Ready", or the first not-ready reason (`Nrdy_*`), alarm notices for IOFault, IntlkTrip,
      FailToStop, FailToStart; overload notification (`Inp_OvldNotify` > 0, severity colored) linking `_Ovld`.
- [ ] Interlock (I) and Permissive (P) indicators: state = 3 if `!Inp_NB*OK || !(Inp_*OK || Sts_BypActive)`, 2 if
      `!Inp_*OK`, 1 if `Sts_BypActive`, else 0. Clickable only with `Cfg_HasIntlkObj` / `Cfg_HasPermObj`; open the
      `<motor>_Intlk` / `<motor>_Perm` **sibling tag** (not a sub-folder).
- [ ] More information button (`Cfg_HasMoreObj`).
- [ ] Maintenance (Table 172): Run Time / Restart Inhibit / Overload buttons visible on `Cfg_Has*Obj` and opening the
      `_RunTime` / `_ResInh` / `_Ovld` tags; Use Run Feedback visible on `Cfg_HasRunFdbk` (code BypassFeedback);
      Bypass Enabled toggle `MCmd_Bypass` / `MCmd_Check` enabled per `MRdy_*` (code BypassInterlocks); Advanced
      button with bad-config badge on `Err_Timer || Err_Sim`.
- [ ] Tab badges: Maintenance "M" on `(Cfg_HasRunFdbk && !Cfg_UseRunFdbk) || Sts_Bypass`; Maintenance "!" on
      `Err_Timer || Err_Sim`; Diagnostics "N" on `Sts_NotRdy`; Alarms "!" on `Err_Alarm`, "I" on `Sts_AlmInh`.
- [ ] Diagnostics: the seven not-ready reasons, reset footnote, Reset button (`ORdy_Reset && Sts_NotRdy`).
- [ ] Advanced (Tables 175–178): fail-to-start / fail-to-stop / max jog timers; Engineering page 1 (8 checkboxes),
      page 2 (stop on I/O fault, stop on fail to start (only with run feedback), interlock always (fixed), horn time,
      sim feedback time with `Err_Sim` outline); HMI (Desc/Label/Tag/Area + 6 navigation checkboxes).
- [ ] Quick display (`-Quick.xml`): state, Stop/Start/Jog, ack-all, command source, I/P, open full faceplate.
      Symbols open it per the `#122` rule (param `quick`: 0 faceplate, 1 Quick for users below Maintenance, 2 Quick).
- No Trends tab: the manual's "Common Trends Tab - Motors" (p.249) applies to drives with a speed PV; the P_Motor
  export has no trends page.

## Checklist: P_CmdSrc (p.71–75)
- [ ] Current source (`Sts_eSrc`) with not-normal badge (`!Sts_Normal`); request indicators from `Sts_bSrc` bits
      (0 Hand, 1/2 OoS, 3 Maint, 4 Ovrd, 5 Ext, 6 ProgLocked, 7 Prog, 8 OperLocked, 9 Oper).
- [ ] Home: Program / Operator / Lock buttons (`OCmd_*`, `ORdy_*`, code CmdSrcOperProg), External Yes/No
      (`XCmd_Acq`/`XCmd_Rel`, hidden when `Cfg_ExtAcqAsLevel`).
- [ ] Maintenance: acquire/release maintenance (`MCmd_Acq`/`MCmd_Rel`, code CmdSrcMaint), Out of Service Yes/No
      (`MCmd_OoS`/`MCmd_IS`, code CmdSrcOutOfService), Advanced (3 engineering pages, radios write 1 = Program).

## Checklist: P_ValveSO (Tables 289, 290, 329–333)
- [ ] Home: valve state (`Val_Sts` captions), Open / Close (`OCmd_Open/Close`, `ORdy_*`, highlighted on `Sts_Opened/Closed`),
      Interlock indicator under the command for the **fail position** (`Cfg_FailOpen`: I under Open), Permissive under the other.
- [ ] Alarms: IOFault, IntlkTrip, FullStall, TransitStall. Not-ready reasons: Perm, Intlk, Fail, IOFault, OoS, CfgErr.
- [ ] Maintenance: Use Closed/Open LS (visible on `Cfg_Has*LS`, "M" when not used), Bypass toggle, Valve Statistics
      button (`Cfg_HasStatsObj` → `<valve>_ValveStats`).
- [ ] Diagnostics: "Limit Switch Failure" warning on `Sts_LSFail`.
- [ ] Advanced: stall timers; Eng 1 (LS present, `Cfg_LSFail` ON/OFF radio, O/X cmd resets, fail open, override bypass);
      Eng 2 (de-energize on I/O fault / transit stall / full stall, interlock always, sim feedback time, horn time); HMI.
- [ ] Symbol GO_P_ValveSO: halves coloured by state, actuator white when energized (`Out`, or the simulated state).

## Checklist: P_ValveC (Tables 292–300)
- [ ] Home: CV bar (limit bands outside `Cfg_MinCV/MaxCV`, target `Val_CVSet`, output `Val_CVOut`), CV entry `OSet_CV`
      (enabled `ORdy_CV` and EnterOperSettings, or OverrideInputs with `MRdy_Rel`), current CV with EU/decimals and
      clamped badge, clicking the CV opens `Cfg_CVNavTag` when `Cfg_HasCVNav`, position `Val_Pos` when `Cfg_HasPosFdbk`.
- [ ] Bump Open/Close visible only on `Sts_IOFault`. Interlock indicator only (no permissive).
- [ ] Maintenance page 1: LS checkboxes, `Cfg_MaxClosedPos`, bypass; page 2: CV rate of change inc/dec.
- [ ] Bad-config badge: `Err_Limit || Err_EU || Err_Raw || Err_Fdbk` (Maintenance), `Err_Alarm` (Alarms).
- [ ] Advanced: Maint 1 (CV, clamps, hold last good / Interlock CV, rate limits), Maint 2 (pulse cycle, deadtime,
      max/min on time, bump time), Eng 1 scaling (feedback raw, CV EU + units, output raw), Eng 2 (LS, LS fail mode, position
      feedback, tracking, override bypass, skip rate limit), Eng 3 (shed on I/O fault, shed action radio, rates, clamp
      to LS), HMI (+ decimal places, CV nav tag).
- Known deviation: FTView's draggable CV slider on the bar is replaced by the numeric entry.
