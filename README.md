# Astronaut Story Game

A realistic story game for Steam, built in **Unreal Engine 5**. Levels and props are modelled
procedurally in **Blender** (Python scripts) and brought into Unreal with one-click import scripts.

| Folder | What's in it |
|---|---|
| `StoryGame/` | The Unreal project (you create it in step 2 below) |
| `GameCode/Story/` | C++ gameplay to drop into the project: press-E interaction, hinged doors (lockable by story flags), branching dialogue from Data Tables, story flags, save/load |
| `Imports/House/`, `Imports/TrainingCenter/` | Levels exported for Unreal: FBX per layer (metres, absolute positions, box UVs) + `layout.json` (object centres, doors, lights, player start) |
| `Tools/` | `setup_project.ps1` (one-time setup), `import_house.py` / `import_training_center.py` (build a level in the open editor), `ue_run.py` (run editor Python from a terminal) |
| `Blender/` | The generators: `build_house.py`, `build_training_center.py`, `build_character.py`, and the `export_*_unreal.py` exporters |
| `Art/` | Built `.blend` files and character exports |
| `Docs/` | Renders, walk plans, the training-center room list (`Docs/training_center/ROOMS.md`) |
| `Examples/` | A sample dialogue Data Table (`Dialogue_Example.json`) |

## The levels
- **Astronaut Training Center**: a 242 × 162 m campus with 36 rooms. A 56 m glass dome rotunda, a neutral buoyancy pool, a centrifuge, a multi-axis trainer, mission control, a lunar yard, a mockup hall, a cafeteria and more. See `Docs/training_center/`.
- **Suburban House**: a furnished two-storey house with doors, lights and walkable rooms. See `Docs/house/`.

## Setup (Windows PC)

### 1. Install (one time)
- **Epic Games Launcher**, then install the latest **Unreal Engine 5** from it.
- **Visual Studio 2022 Community**, with the **Game development with C++** workload ticked (and in its details, **Unreal Engine installer** and a **Windows 10/11 SDK**).
- **Git**, ideally via **GitHub Desktop**. It also installs Git LFS, which keeps large Unreal files out of the repo history.
- **Python 3** (python.org). Only needed for `Tools/ue_run.py`.

### 2. Get the repo and create the Unreal project
1. Clone this repo, e.g. with GitHub Desktop -> File -> Clone repository -> `astronaut-story-game` into `C:\Dev`.
2. Open Unreal -> **Games** -> **Third Person** -> **C++**.
   - **Project Location** = the repo folder (e.g. `C:\Dev\astronaut-story-game`)
   - **Project Name** = `StoryGame`

   Click **Create**. When the editor opens, close it.
3. In the repo folder, open PowerShell and run:
   ```
   powershell -ExecutionPolicy Bypass -File Tools\setup_project.ps1
   ```
   This copies the gameplay code in, enables the Python plugins, and turns on Python remote execution.
4. Double-click `StoryGame\StoryGame.uproject` and click **Yes** to rebuild. If the build fails, open `StoryGame.sln` in Visual Studio, build, and send Claude the error.
5. Commit and push. The project is now part of the repo; generated folders are ignored by `.gitignore`.

### 3. Bring in a level
1. In the editor: **File -> New Level -> Basic** -> save it (e.g. `Maps/TrainingCenter`).
2. **Tools -> Execute Python Script...** -> `Tools/import_training_center.py`, or `Tools/import_house.py`.

   You can also run it from a terminal while the editor is open:
   ```
   python Tools\ue_run.py Tools\import_training_center.py
   ```
3. Press **Play**. You spawn on the plaza in front of the dome.

### 4. Make it playable
- Open the player Blueprint (`BP_ThirdPersonCharacter`) -> **Add -> Interaction** -> Compile. Press **E** on doors.
- Dialogue: import `Examples/Dialogue_Example.json` as a Data Table (row type **DialogueRow**). Add a **Talk** component to an NPC and pick the table.
- Characters: build them in **MetaHuman Creator**.
- Materials: **Window -> Fab** for photoreal materials and props. Every mesh has 1 m box UVs, so tiling materials fit.

## Working with Claude on this project
- **In the cloud (claude.ai/code):** Claude edits the Blender generators, re-exports levels, writes C++ and scripts, and pushes to this repo. You pull and press Import.
- **Connected to your PC:** Claude can build the C++, run `Tools/ue_run.py` to place and edit things in your open editor, and check the results.
  1. In the **Claude desktop app** -> Settings -> Claude Code -> **Remote Control**, add this repo folder.
  2. In the Claude Code session, ask Claude to connect to it and approve the request on your PC.

  Alternatively, start a Claude Code session in the desktop app directly in this folder.

## Rebuilding the Blender content
Needs Blender 5.2 (or the `bpy` 5.2 Python module):
```
blender -b --factory-startup --python Blender/build_training_center.py           # renders + .blend
blender -b --factory-startup --python Blender/export_training_center_unreal.py   # -> Imports/TrainingCenter
blender -b --factory-startup --python Blender/build_house.py
blender -b --factory-startup --python Blender/export_house_unreal.py             # -> Imports/House
```

## Licences
- Unreal Engine: free until $1M gross revenue, then 5% royalty.
- MetaHuman: free with Unreal. Check the current licence before shipping.
- Steam: US$100 Steam Direct fee per game.
- The character base mesh in `Blender/character/mh/` is MakeHuman CC0 (public domain).
