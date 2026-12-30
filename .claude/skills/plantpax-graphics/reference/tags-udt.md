# Tags: OPC UDTs and AOI semantics

## Getting the member list
The user drags one AOI instance from the OPC browser (device `PlantPAX_PLC`) into `[default]`. The gateway
writes it to `config/resources/core/ignition/tag-definition/default/<instance>/` (nested `tags.json`).
`scripts/build_udt_import.py` turns that into the UDT. Don't hand-write member lists.

## UDT shape
```json
{"name": "<Obj>", "tagType": "UdtType",
 "parameters": {"PLC": {"dataType": "String", "value": "PlantPAX_PLC"},
                "AOITag": {"dataType": "String", "value": ""}},
 "tags": [ {"name": "Cfg_EU", "tagType": "AtomicTag", "valueSource": "opc", "dataType": "String",
            "opcServer": "Ignition OPC UA Server",
            "opcItemPath": {"bindType": "parameter", "binding": "ns=1;s=[{PLC}]{AOITag}.Cfg_EU"}},
           {"name": "HiHi", "tagType": "Folder", "tags": [ ... "{AOITag}.HiHi.Val_Notify" ... ]} ]}
```
- Sub-objects (P_Alarm `HiHi`/`Hi`/`Lo`/`LoLo`/`Fail`, P_Gate `*Gate`, …) are folders.
- `Wrk_*` internal members are omitted.
- Instances: `{"name": "<AOI tag>", "tagType": "UdtInstance", "typeId": "PlantPAX/<Obj>", "parameters": {PLC, AOITag}}`
  in folder `PlantPAX_Demo`. Views reference `[default]PlantPAX_Demo/<instance>`.

## Import file
`{"tags": [{"name":"_types_","tagType":"Folder","tags":[{"name":"PlantPAX","tagType":"Folder","tags":[UDT]}]},
          {"name":"PlantPAX_Demo","tagType":"Folder","tags":[instances]}]}`
- Designer → Tag Browser → select the `[default]` provider root → Import Tags → this file → collision policy **Overwrite**.
- A bare JSON array (the on-disk `udts.json` format) fails with "Not a JSON Object".
- Never edit `config/resources/.../tag-definition` or `tag-type-definition` on disk to change tags. The running gateway
  does not pick it up, and the Designer may later delete it.
- After import, the raw dragged-in instance folders duplicate the UDT. Tell the user to delete them.

## AOI member semantics (PlantPAX 4.x/5.x)

| Prefix | Meaning | HMI use |
|---|---|---|
| `Cfg_` | configuration | bidirectional entry (maintenance / advanced) |
| `Cfg_Has<X>` | feature/alarm exists | enables the feature; `Cfg_Has<Alm>Alm` = alarm configured |
| `Cfg_No<X>` | feature disallowed | show **inverted** ("Allow …") |
| `MCmd_` / `OCmd_` / `PCmd_` | maintenance / operator / program command | pulse True with `system.tag.writeBlocking`; the PLC clears it |
| `MRdy_` / `ORdy_` | command ready | enable the matching button only when true |
| `MSet_` / `OSet_` / `Set_` | setpoints from the HMI | numeric entry |
| `Sts_` | actual state | drives displays and toggles (e.g. toggle "YES" = `Sts_SubstPV`) |
| `Val_` / `Val` | values | displays |
| `Inp_` | inputs from logic/IO | displays (`Inp_Sim` = simulation active) |
| `Err_` | configuration errors | diagnostics banners, header bad-config icon |
| `Alm_` | alarm bits | |
| `SrcQ`, `SrcQ_IO` | source/quality code | color + text map (below) |

- The `MRdy_*` bit for a mode means "can switch to it". It is true when that mode is **not** active. For displays, use `Sts_*`,
  not `MRdy_*`. Example: `MRdy_SubstPV` is true when the PV is NOT substituted.
- Toggle switch pattern: `selected = {view.custom.Sts}`, onChange (guard `if origin != 'Browser': return`) writes
  `MCmd_<On>` or `MCmd_<Off>` True.
- Entries that only make sense in a mode use `enabled = {view.custom.Sts}`.
- `Val_Notify` / `Val_NotifyAll`: `floor(n/2)%8` = severity (1 Low … 4 Urgent), `n%2` = unacknowledged.
- P_Alarm members: `Alm`, `Ack`, `Disabled`, `Shelved`, `Suppressed`, `Cfg_Exists`, `Cfg_Cond` (text),
  `Val_Notify`, `ORdy_Ack/Reset/Shelve/Unshelve`, `MRdy_Enable/Disable/Test`, and the matching `OCmd_`/`MCmd_`.

## SrcQ codes

| Code | Text | Color |
|---|---|---|
| 1 | Normal | `#7FD17F` |
| 10 | Simulated | `#80C0FF` |
| 16 | Uncertain | `#FFF3B0` |
| 18 | Substitute PV in use | `#80C0FF` |
| 19 | The input device is disabled | `#B0B0B0` |
| 32 | Input Fail | `#E040E0` |
| 34 | Bad Quality | `#E040E0` |
| 35 | Configuration Error | `#E040E0` |
| other | ??? | `#B0B0B0` |
