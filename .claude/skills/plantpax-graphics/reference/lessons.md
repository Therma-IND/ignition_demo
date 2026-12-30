# Lessons: user preferences and gotchas (append new ones after each object)

## UI preferences (from the P_AIn build)
- Faceplate navigation uses **icons, not words**, through the shared `Common/Nav_Tabs` view (flex root).
- Reusable pieces (nav, footers like Sub_PV, alarm rows) are separate views embedded where needed, not copies.
- Colors come from the P_AIn Perspective views (palette in SKILL.md), never from FTView.
- **Read-only values never look like inputs**: no white background, no border. Blue bold value plus EU label.
- Show engineering units beside every real and substitute value.
- Toggles read the actual state (`Sts_*`): "YES" means the mode is in use.
- Entries are enabled only when they're meaningful (e.g. substitute value only while substitute is in use).
- Mode-dependent labels change wording and value (Simulation PV vs. "Scaled PV from input").
- Maintenance content is centered. A single shared value (one deadband for two limits) sits midway between them.
- Alarm rows: inactive (disabled / not configured) rows are greyed out with faint text, and every control except Enable/Disable is disabled.
  A not-configured alarm must still be enableable (`Cfg_Has<Alm>Alm`).
- Every maintenance tab has the Advanced Properties button (top-left, `material/tune`).
- The user often asks clarifying follow-ups. When a requirement is ambiguous, ask with options rather than guess.

## Perspective gotchas
- Script transforms go **inside** `"binding"` (`binding.transforms`). Outside it they are silently ignored or
  break type checks (e.g. "instances: object found, array expected" on a flex repeater).
- Property `onChange` scripts fire for binding updates too. Guard user-only logic with `if origin != 'Browser': return`.
- A `numberFormat` pattern driven by decimals: `substring("0.0000000",0,if(dec=0,1,2+dec))`.
- Bidirectional bindings can't invert. Use an expression binding for display plus an onChange write (`inverted_checkbox`).

## Ignition / workflow gotchas
- Disk edits are not live: project scan, then Designer File → Update Project. Don't save in the Designer before updating.
- Tags: deliver an import JSON (`{"tags":[...]}`), never edit tag files on disk.
- The Designer re-saves views with sort_keys / indent 2. Write the same format to keep diffs small.
- Hand-off files go in `For_Claude/` (gitignored).
- Git: don't run git unless asked. A stale `.git/index.lock` blocks commits (delete it only when no git process
  is running). A VS Code commit without a message waits on the `COMMIT_EDITMSG` tab until it's closed.

## Learned on P_DIn
- The user may put exports in `For_Claude/<Obj>/` with varying prefixes (`(RA-FRAME)`), and the advanced export can be
  for the `<Obj>Adv` variant. Glob for files; build only what the plain object's UDT supports.
- **View folders can be read-only** for the user's account after a Designer save (gateway rewrites them as SYSTEM).
  Test write access first; stage into `For_Claude/<Obj>_views/` and ask for an admin `icacls` grant (see SKILL.md).
- The P_DIn symbols `GO_P_DIn1` / `GO_P_DInCircle*` are hidden while the input is normal (FTView group visibility).
  Keep the root clickable and hide a `Body` container instead, and say so on the overview screen.
- P_AIn Diagnostics labels now follow the manual: "Raw Input" and "Scaled PV from input". A third row, "PV in use (Val)", shows
  "Substitute PV in use" or "Simulation active".
- New view folders written on disk did not show in the Designer after a project scan + Designer restart; a
  **gateway restart** fixed it. Tell the user this in the deploy steps.
- The user wants **linked faceplates flagged as questions** (P_Gate was mentioned only under "left out" and they
  asked why it wasn't flagged). See "Linked faceplates" in SKILL.md.
- P_DIn has both parent timing (`Cfg_GateDly`, `Cfg_TgtDisagreeOnDly/OffDly`) and gate timing
  (`TgtDisagreeGate/Cfg_GateDly`, `Cfg_OnDly`, `Cfg_OffDly`). FTView's P_Gate faceplate writes the gate members.
  Unverified which one the AOI uses (one may overwrite the other each scan): ask the user to test.

## Learned from the spec check (PROCES-RM014, 2026-12-30)
- **Build from the manual, not just the XML.** The FTView export holds layout. The manual says what each element
  does. The first P_AIn/P_DIn builds passed every member check but still missed manual behaviour:
  - threshold-name → P_Gate links;
  - alarm-name → P_Alarm faceplate;
  - Test Alarm and Severity entry;
  - tab badges for bad config and maintenance bypass;
  - the Alarms tab outline colored by severity.

  Read the object's manual section before building (see `rockwell-spec.md`).
- **Every `Display ...` command in the FTView faceplate XML is a required link.** Grep them out and account for
  each one: P_Gate (`#102Gate`), P_Alarm (`#2.#102.HMI_Type`), `_More`, `_Chan`, Advanced.
- **Copy FTView enable/visibility expressions, not just the bindings.** The Substitute PV toggle was always
  enabled. FTView enables it only on `(Sts_SubstPV and MRdy_InpPV) or (not Sts_SubstPV and MRdy_SubstPV)`.
- **Don't invent a stand-in for a missing link.** P_AIn's "Display More Information" button switched to the
  Diagnostics tab. The spec says it opens `<tag>_More`'s faceplate and is visible only if `Cfg_HasMoreObj`.
- **Severity colors:** decided 2026-12-30. All four are Rockwell's: `#916AAD`, `#F5E11B`, `#EC8629`, `#E22028`.
- Notify = 1 (returned to normal, unacknowledged) must show a **white** blinking border. Rows and notices that are
  visible only while `Alm` is true hide this state.
- Bar ranges and threshold markers must take **the alarm's severity color** (`<Alm>/Val_Notify`), not fixed
  amber/orange.
- PDF tooling here: `pdftotext` (ucrt64) for text, PyMuPDF (`fitz`) for page images. The Read tool can't render
  PDFs (no pdftoppm).

## Learned while applying the spec fixes (2026-12-30)
- **All FTView exports for the library** are in `For_Claude/PlantPAX XML files/` (160 files). Check there before
  asking for an export.
- `GO_P_AIn_IndicatorM` used `{view.custom.Notify}` but never bound it, so its alarm colors could never show.
  After building, check that every `{view.custom.X}` used has a binding or a default.
- FTView's `MRdy_SubstPV`/`MRdy_InpPV` visibility is on the substitute **toggle halves**: they enable the switch.
  The value entry is enabled by `Sts_SubstPV`.
- `Nav_Tabs` now takes `badCfgTabs`, `maintTabs` and `alarmNotify`. Bind them on every faceplate.
- The P_Alarm faceplate exists: `Faceplates/P_Alarm_Faceplate`, 500×340, tagPath = alarm folder. Its Advanced
  popup is `P_Alarm_Advanced`. `Common/AlarmRow` opens it when the alarm name is clicked.
- **Faceplate trends** use `view_helpers.history_binding()`: `system.tag.queryTagHistory` on `<tag>/Val`, polled
  every 5 s, queried only while the tab is visible. They need `Val` historized in the UDT (a history provider on
  the gateway). Trend navigation buffer: 60 min.
- More Information (`view_helpers.MORE_SCRIPT`): visible only when `Cfg_HasMoreObj`. It opens
  `<tag>_More` using its `HMI_Type`.
- Gateway user source policy here: min 8 characters, complexity 3, can't contain "password" or the username.
  Weak demo passwords will be rejected. Users and roles are gateway config: don't edit `users.json` on disk.
- No 4.10 edition of PROCES-RM014 exists online. Use RM014F (v4.0); the PLC runs 4.10.

## Security and history setup (2026-12-30)
- The user created the roles Operator, Maintenance and Engineer (plus the existing Administrator), with one user
  each: `oper`, `main`, `eng`. This gateway is a sandbox: the org dev-environment rules don't apply here (user
  statement).
- Security mapping, from the FTView codes:
  - Operator: ack, reset, shelve, operate.
  - Maintenance: substitute PV, simulation/test, thresholds, gate delays, timers, disable alarm.
  - Engineer: behavior, HMI text, alarm configuration, area.
- History provider is named **`Historian`**. `build_udt_import.py` historizes `Val` by default (`--history`,
  `--provider`). Re-import the UDT with Overwrite after changing it.
- The Help button is left out by user decision.

## Learned on P_Motor (2026-12-30)
- **Linked objects are sibling tags**, not sub-folders: `<motor>_Intlk`, `_Perm`, `_Ovld`, `_ResInh`, `_RunTime`,
  `_More` (FTView `#2_Intlk`). Dragging the motor in does not bring them; ask for them separately. Only `CmdSrc` and
  the P_Alarm blocks are sub-folders. Use `view_helpers.nav_obj_script()` so each link opens
  `<HMI_Type>_Faceplate` and starts working when that faceplate is built.
- P_Intlk / P_Perm use arrays and bit fields (`Cfg_CondTxt[n]`, `Sts_Intlk.n`, `MSet_Bypass.n`). Don't build them
  until a real instance is dragged in and its tag layout is known.
- DINT bit references (`SrcQ.3`, `Sts_bSrc.6`) are `getBit({view.custom.X},n)=1` in Perspective; the dragged tags
  are the whole integer.
- Momentary FTView buttons (`setToOneOnPressZeroOnRelease`, e.g. Jog) → `view_helpers.momentary_events()`.
- The PDF page offset changes by chapter (Ch.5: PDF = printed + 2). Locate pages by searching the text.
- P_Motor's UDT uses `Nrdy_*` while the FTView export mixes `NRdy_*` and `Nrdy_*`. Ignition tag paths are not
  case-sensitive, but bind the UDT spelling.
- Motor body colors (FTView `#F0F0F0` running / gray stopped / `#93C2E4` transitioning) were mapped to palette
  roles: `#FFFFFF` running, `#9A9A9A` stopped, `#80C0FF` starting/stopping/jogging.
- `Common/Nav_Tabs` gained `notRdyTabs` ("N" badge) and `inhTabs` ("I" badge) for FTView's Sts_NotRdy / Sts_AlmInh
  tab alerts. Empty by default, so older faceplates are unaffected.
- New security codes: BypassFeedback, BypassInterlocks (Maintenance, user decision); CmdSrcOperProg (Operator),
  CmdSrcMaint and CmdSrcOutOfService (Maintenance) were assigned by analogy and need user confirmation.
- Symbols take a `quick` param (FTView `#122`): 0 = faceplate, 1 = Quick display for users below Maintenance,
  2 = always Quick display.

## Learned on P_ValveSO / P_ValveC (2026-12-30)
- Device builders now live in `scripts/device_helpers.py` (extracted from the P_Motor build). Start new device objects
  from it; check `build_*` scripts in the scratchpad only for layout ideas.
- P_ValveSO puts the Interlock indicator under the command for the valve's fail position (`Cfg_FailOpen`); build two
  variants with opposite visibility.
- P_ValveC links to its CV source by **name** (`Cfg_CVNavTag`, a string in the PLC). Resolve it relative to the
  valve's folder and open it by `HMI_Type`.
- Coordinate positions can be bound (`position.x`, `position.width`) to animate bars/pointers like FTView
  `animateHorizontalPosition` / `animateFill`.
- Avoid `text` elements inside `ia.shapes.svg`; overlay a label instead (support not verified).
- Security code EnterOperSettings (operator setpoints) set to Operator, pending user confirmation.
