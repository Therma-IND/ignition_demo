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
- `P_AIn_Faceplate` page Diagnostics `lblSim` switches on `Sts_SubstPV`, not `Inp_Sim`: check with the user whether intended.
- New view folders written on disk did not show in the Designer after a project scan + Designer restart; a
  **gateway restart** fixed it. Tell the user this in the deploy steps.
- The user wants **linked faceplates flagged as questions** (P_Gate was mentioned only under "left out" and they
  asked why it wasn't flagged). See "Linked faceplates" in SKILL.md.
- P_DIn has both parent timing (`Cfg_GateDly`, `Cfg_TgtDisagreeOnDly/OffDly`) and gate timing
  (`TgtDisagreeGate/Cfg_GateDly`, `Cfg_OnDly`, `Cfg_OffDly`). FTView's P_Gate faceplate writes the gate members.
  Unverified which one the AOI uses (one may overwrite the other each scan): ask the user to test.
