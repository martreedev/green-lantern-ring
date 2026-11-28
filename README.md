# Green Lantern Power Ring

A wearable, light-up Green Lantern ring with a matching forearm controller and a
charging power battery. Everything here is 3D printed on a **Bambu Lab A1 mini**,
wired by hand, and controlled by Arduino/ESP32 firmware.

| Assembly | What it is | CAD | Firmware |
|---|---|---|---|
| [Ring](ring/) | Clear-green signet ring, one green LED behind a translucent insert | `ring_v3.py` (final) | none |
| [Forearm pods](forearm/) | Squeeze-to-blast LED driver + LiPo power pod | `forearm_box.py` | `ring_led.ino` |
| [Lantern](lantern/) | Power battery with a ring slot that presses a button | `lantern.py` | `lantern_audio.ino` |

**Start here: [GREEN LANTERN RING PROJECT.md](GREEN_LANTERN_RING_PROJECT.md)** — it has the
full parts list, print settings, wiring, assembly steps and a section for every code file.

## Quick print list

* **Ring:** `ring/stl/ring_v3_body.stl` + `ring/stl/emblem_insert_v3.stl` (transparent green PLA)
* **Forearm:** `forearm/stl/pod housing/pod_*_base.stl` + `pod_*_lid.stl` (white/black PLA)
* **Lantern:** every STL in `lantern/stl/` (white + transparent green PLA)

Sliced Bambu projects (`.gcode.3mf`) are in the project's `gcode/` folder (for the forearm:
`stl/pod housing/gcode/`) if you want the exact settings that were used.

## Regenerating the models

The CAD is scripted in FreeCAD 1.1, not hand-modelled:

```powershell
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" ring\ring_v3.py
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" lantern\lantern.py
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" forearm\forearm_box.py
```

Each script writes into its own `stl/` and `cad/` folders.

## Repo layout

```
ring/                ring models, STLs, reference images
lantern/             lantern model, STLs, audio, firmware
forearm/             pod model, driver PCB (KiCad), firmware, tools
materials needed/    DigiKey cart / order exports
legacy/              superseded models and the old one-piece forearm box
```

Licence: personal project, no licence applied. Ask before republishing the models.
