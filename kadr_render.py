"""Command-line renderer for KADR projects.

Examples:
  python kadr_render.py episode.json --csv exposure.csv
  python kadr_render.py episode.json --output shot.mp4
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from kadr_core import normalize_shot, export_video, write_exposure_csv, shift_action, save_project

def main() -> int:
    parser = argparse.ArgumentParser(description="Render KADR without opening the editor")
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--csv", type=Path, default=None)
    parser.add_argument("--shift", nargs=2, metavar=("ACTION_ID", "FRAMES"),
                        help="shift one keyframe action and save the project")
    args = parser.parse_args()
    shots = [normalize_shot(x) for x in json.loads(args.project.read_text(encoding="utf-8"))]
    if args.shift:
        action_id, offset = args.shift
        for shot in shots:
            try:
                shift_action(shot, action_id, int(offset))
                break
            except KeyError:
                continue
        else:
            parser.error(f"unknown action: {action_id}")
        save_project(args.project, shots)
    # Project assets are portable. Resolve paths from the project folder only
    # for the render process, leaving the JSON readable on another machine.
    for shot in shots:
        for key in ("bg", "actor"):
            value = shot.get(key)
            if isinstance(value, str) and value and not Path(value).is_absolute():
                shot[key] = str((args.project.parent / value).resolve())
        for row in shot.get("exposure", []):
            value = row.get("image")
            if value and not Path(value).is_absolute():
                row["image"] = str((args.project.parent / value).resolve())
        for track in shot.get("tracks", []):
            for key in ("image",):
                value=track.get(key)
                if value and not Path(value).is_absolute():
                    track[key]=str((args.project.parent/value).resolve())
            for action in track.get("keyframes", []):
                action["poses"]=[str((args.project.parent/p).resolve()) if not Path(p).is_absolute() else p for p in action.get("poses", [])]
    csv_path = args.csv or args.project.with_name("exposure.csv")
    write_exposure_csv(csv_path, shots)
    if args.output:
        export_video(args.output, shots)
        print(args.output)
    print(csv_path)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
