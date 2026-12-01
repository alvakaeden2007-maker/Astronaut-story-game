"""Import the TrainingCenter kit (Imports/TrainingCenter/) into the open Unreal level. See import_level.py."""

import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "import_level.py"),
               init_globals={"LEVEL": "TrainingCenter"}, run_name="__main__")
