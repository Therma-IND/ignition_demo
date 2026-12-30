# FactoryTalk View SE XML → Ignition Perspective

## Geometry
- FTView pixels map 1:1 to coord-container pixels. `gfx_xml.py --group` already offsets children to the group's
  top-left. Round up to tidy values (even numbers) and keep touch targets ≥ 20 px.
- A symbol's `defaultSize` is the group's bounding box, plus a few px if the alarm border (`lineWidth` 3) needs room.
- FTView fonts are Arial in points. Use px about 1.35× (8 pt → 11 px, 10 pt → 13 px, 11 pt bold → 15 px bold).

## Elements

| FTView XML element | Perspective |
|---|---|
| `text` | `ia.display.label` (caption → `props.text`) |
| `stringDisplay` | label, text bound to `{view.custom.X}` |
| `numericDisplay` | label (use `view_helpers.value_label`). Format with `numberFormat()`; `dynamicDecimalPlace` connection → `Cfg_PVDecPlcs` pattern (see symbols.md) |
| `numericInput` | `ia.input.numeric-entry-field`, `props.value` bidirectional tag binding |
| `stringInput` | `ia.input.text-field`, bidirectional |
| `multistateIndicator` | label whose background/text/icon comes from a map transform or `switch()` on the Indicator expression. States with images → icon or text glyph |
| `button` with `releaseAction` `NavToFaceplate …` | symbol root `onClick` → `open_faceplate_script(obj)` |
| `button` with `NavToQuick` / `#122` logic | drop; there is no quick display in Perspective |
| `button` that sets a tag (`Set`, `Toggle`, `= 1` on an `MCmd_`/`OCmd_`/`PCmd_`) | `cmd_button` (pulse True), enabled by the matching `MRdy_`/`ORdy_` |
| `button` with `Display "(RA-BAS) …"` / `Abort` | navigation: open the matching popup/view, or `closePopup` |
| `rectangle` / `roundedRectangle` | label with background, border and `borderRadius` styles |
| `line` | label 1–2 px high/wide with a background, or `ia.shapes.svg` |
| `polygon` / `ellipse` / `arc` | `ia.shapes.svg` (or a label if it is just a box/circle) |
| `image` | material icon, a Flintium SVG path, or a text glyph label. Never embed FTView bitmaps |
| `scale` | labels at the tick values (see P_AIn_Bar) |
| `group` named `GO_*` that is a library object (e.g. "(RA-BAS) Common Faceplate Objects") | embedded view, reused from `Faceplates/Common/` if it exists, otherwise created there |
| plain `group` | flatten the children into the parent coord container, unless a group-level animation (visibility) applies; then use a coord container |
| `activeX`, `trend`, HistTrend groups | flag to the user. Use an `ia.chart.*` component only if asked |
| FTView faceplate tab buttons (`GroupTabButtons`, `GO_TabButton*`, `TabButton_*`) | **never converted**: the faceplate embeds `Common/Nav_Tabs`. Use them only to learn which tabs exist and their order |

## Animations

| FTView animation | Perspective |
|---|---|
| `animateVisibility expression=E expressionTrueState=visible` | `propConfig["meta.visible"] = expr(E')` (invisible → `!(E')`) |
| `animateColor expression=E` with `<color value=n>` states | expression on `props.style.backgroundColor`/`color`/`borderColor`: `switch(E', n1, c1, n2, c2, …, default)`, colors mapped to the palette |
| `foreBehavior="blink"` colorA/colorB | `if({view.custom.Blink}=1, colorB, colorA)` with the standard `custom.Blink` expression |
| `animateFill` (bar) | inner label whose height (or width) is an expression: `(PV-min)/(max-min)*H`, clamped 0..H, and `y = H - height` for bottom-up fill |
| `animateVerticalPosition` / `animateHorizontalPosition` | `position.y`/`x` expression bindings scaled the same way (threshold markers on bars) |
| `animateHeight` / `animateWidth` | `position.height`/`width` expression |
| `animateTouch` / `animateHorizontalSlider` | flag: rare in PlantPAX graphics |

## Expressions
- Parameter `#102` (object tag) → the view's `params.tagPath`. `{#102.Member}` → bind `{1}/Member` to a
  `custom.Member` property and use `{view.custom.Member}`. Faceplates use `#2` the same way; `#1` in
  faceplates is often the same object or a related one, so check the parameter description.
- `#103` (path / program scope), `#120`/`#121` (display position), `#122` (quick display): ignore.
- Bit access `{#102.SrcQ.3}` → `floor({view.custom.SrcQ}/8)%2=1` (bit n → `/2^n`).
- Operators: `and` → `&&`, `or` → `||`, `not` → `!`, `<>` → `!=`, `=` stays `=`.
- `if A then B else C` → `if(A, B, C)`. Chained `else if` → nested `if()` or `switch()`/`case()`.
- `CurrentUserHasCode(...)` and other FTView security functions: drop. Security is handled separately if the user asks.
- String literal `"#122"` comparisons: drop with the quick-display logic.
- Tooltips `/*S:0 {#102.Cfg_Tag}*/: /*S:0 #102.Cfg_Desc*/` → `meta.tooltip.text` expression `{view.custom.Tag} + ": " + {view.custom.Desc}`.

## Commands (button `releaseAction`)
- `Set {#102.X} 1` / `Toggle {#102.X}` → `system.tag.writeBlocking([self.view.params.tagPath + '/X'], [True])` (Toggle → `not current`).
- `NavToFaceplate #102 …` → open `<Obj>_Faceplate` (see symbols.md).
- `Display "(RA-BAS) <Obj>-Advanced" …` → `system.perspective.openPopup` of `<Obj>_Advanced` with `params={'tagPath': tp}`.
- VBA-driven behavior (`ThisDisplay` code): flag to the user, then reimplement only if the purpose is clear.
