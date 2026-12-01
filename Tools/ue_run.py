"""
Run Python in the OPEN Unreal Editor from a terminal, using Unreal's own remote-execution
protocol. This is how Claude drives the editor when it is connected to your PC.

  python Tools/ue_run.py Tools/import_house.py          run a script file in the editor
  python Tools/ue_run.py -c "unreal.log('hello')"       run a statement
  python Tools/ue_run.py --ping                         list the editors it can see

Needs: the editor open with Python remote execution on (Tools/setup_project.ps1 sets it, or
Project Settings > Plugins > Python > Enable Remote Execution), and Python 3 on this PC.
The protocol module ships with the engine; set UE_ROOT if your engine is not in the default
Epic Games folder (e.g. set UE_ROOT=D:\\Epic\\UE_5.6).
"""

import argparse
import glob
import os
import sys
import time


def find_remote_execution():
    roots = []
    if os.environ.get("UE_ROOT"):
        roots.append(os.environ["UE_ROOT"])
    for base in (r"C:\Program Files\Epic Games", r"D:\Program Files\Epic Games", r"C:\Epic Games", r"D:\Epic Games"):
        roots += sorted(glob.glob(os.path.join(base, "UE_5*")), reverse=True)
    for r in roots:
        hits = glob.glob(os.path.join(r, "Engine", "Plugins", "**", "PythonScriptPlugin", "Content", "Python",
                                      "remote_execution.py"), recursive=True)
        if hits:
            return os.path.dirname(hits[0])
    sys.exit("Couldn't find the engine's remote_execution.py - set UE_ROOT to your UE_5.x folder.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("-c", "--command")
    ap.add_argument("--ping", action="store_true")
    ap.add_argument("--timeout", type=float, default=8.0)
    a = ap.parse_args()

    sys.path.insert(0, find_remote_execution())
    import remote_execution as rex  # noqa: E402

    ex = rex.RemoteExecution()
    ex.start()
    t0 = time.time()
    while not ex.remote_nodes and time.time() - t0 < a.timeout:
        time.sleep(0.2)
    nodes = ex.remote_nodes
    if not nodes:
        ex.stop()
        sys.exit("No Unreal Editor answered. Is it open, with Python remote execution enabled?")
    if a.ping:
        for n in nodes:
            print(n.get("project_name"), n.get("engine_version"), n.get("node_id"))
        ex.stop()
        return
    ex.open_command_connection(nodes[0]["node_id"])
    try:
        if a.file:
            path = os.path.abspath(a.file).replace("\\", "/")
            res = ex.run_command(path, unattended=True, exec_mode=rex.MODE_EXEC_FILE)
        else:
            res = ex.run_command(a.command or "", unattended=True, exec_mode=rex.MODE_EXEC_STATEMENT)
    finally:
        ex.close_command_connection()
        ex.stop()
    for line in res.get("output", []):
        print(f"[{line.get('type')}] {line.get('output')}")
    if res.get("result") not in (None, "None", ""):
        print("result:", res.get("result"))
    sys.exit(0 if res.get("success") else 1)


if __name__ == "__main__":
    main()
