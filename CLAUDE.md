# Notes for Claude

First-person story game for Steam in Unreal Engine 5 (project from the First Person C++ template). Owner works on a Windows PC; cloud sessions can't run
Unreal, so changes to levels happen in Blender here and are imported on the PC.

- **Blender generators** (`Blender/`) are the source of truth for levels: edit the Python, re-run
  the `export_*_unreal.py` script, commit the new `Imports/<Level>/` files. Runs headless with the
  `bpy` 5.2 module (`pip install bpy==5.2.5` into a Python 3.13 venv). Renders are slow on CPU, so
  use `--samples 16 --res 800x500 --views a,b` for checks.
  - Training center plan = rectangles in `Blender/training_center/plan.py` (walls and doors are
    generated from the grid; `circle=` makes round spaces, `roof="vault"|"dome"` curved roofs).
  - House = `Blender/house/` (studs; 1 stud = 0.28 m). `house/clearance.py` checks walkability.
- **Unreal import**: `Tools/import_level.py` (via `import_house.py` / `import_training_center.py`)
  solves the axis/unit mapping from `layout.json` centres, so FBX axis settings don't matter.
- **C++ gameplay**: canonical copy is `GameCode/Story/` until the owner has created `StoryGame/`
  and run `Tools/setup_project.ps1`. After that, edit `<Project>/Source/<Project>/Story/` and
  delete `GameCode/`. The owner's project is `AstronautStory` (module `AstronautStory`); `GameCode/` uses `STORYGAME_API`, which `setup_project.ps1` rewrites to the project's `<NAME>_API` when copying, so keep `STORYGAME_API` in `GameCode/`. Not compiled in the
  cloud. Ask the owner for build errors (or build it yourself when connected to their PC).
- **Driving the editor** when connected to the owner's PC: `python Tools/ue_run.py <script.py>`
  or `-c "<statement>"` (Unreal's Python remote execution; must be enabled, see setup script).
- Characters: the owner wants photoreal. Use MetaHuman in Unreal. The MakeHuman-based Blender
  character (`Blender/build_character.py`) is a fallback.
- Don't commit `StoryGame/Binaries|Intermediate|Saved|DerivedDataCache` (see `.gitignore`).
