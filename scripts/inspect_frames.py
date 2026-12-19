#!/usr/bin/env python3
"""
scripts/inspect_frames.py

A visual quality inspection tool for the Crime Scene Graph dataset.
Displays extracted frames one by one in an OpenCV window, allowing you to
inspect visual quality, body posture, lighting, and scene progression.

Usage:
    python scripts/inspect_frames.py                           # Inspects 10 baseline frames
    python scripts/inspect_frames.py frames/interaction_frames # Inspects key interaction frames

Controls:
- Any Key / Spacebar / Right Arrow : Next frame
- 'b' / Left Arrow                 : Previous frame
- 'q' / Esc                        : Quit inspection
"""

import csv
import sys
from pathlib import Path

try:
    import cv2
except ImportError:
    print("\n[ERROR] OpenCV is not installed. Run: pip install -r requirements.txt\n")
    sys.exit(1)


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_frames(target_dir: Path) -> list[dict]:
    manifest_candidates = [
        target_dir / "manifest.csv",
        target_dir / "frame_manifest.csv",
        target_dir / "action_scan_manifest.csv"
    ]

    manifest_path = None
    for m in manifest_candidates:
        if m.exists():
            manifest_path = m
            break

    frame_list = []
    if manifest_path is not None:
        try:
            with open(manifest_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    fname = row.get("image_filename") or row.get("filename")
                    if fname:
                        img_path = target_dir / fname
                        if img_path.exists():
                            frame_list.append({
                                "path": img_path,
                                "filename": fname,
                                "index": row.get("frame_index", "N/A"),
                                "timestamp": row.get("timestamp_seconds", "N/A")
                            })
        except Exception as e:
            print(f"[WARNING] Could not parse manifest ({e}). Scanning directory directly...")

    if not frame_list:
        raw_files = sorted(target_dir.glob("*.jpg"))
        for p in raw_files:
            if "contact_sheet" in p.name.lower() or "scan" in p.name.lower():
                continue
            frame_list.append({
                "path": p,
                "filename": p.name,
                "index": "N/A",
                "timestamp": "N/A"
            })

    return frame_list


def main():
    project_root = get_project_root()

    if len(sys.argv) > 1:
        target_dir = Path(sys.argv[1]).resolve()
    else:
        target_dir = project_root / "frames"

    print("=" * 65)
    print(" Crime Scene Graph: Visual Quality Inspection Tool ")
    print("=" * 65)
    print(f"Target folder: {target_dir}")

    if not target_dir.exists():
        print(f"\n[ERROR] Directory not found: {target_dir}")
        sys.exit(1)

    frame_list = load_frames(target_dir)

    if not frame_list:
        print(f"\n[ERROR] No frame images found in {target_dir}.")
        sys.exit(1)

    print(f"Loaded {len(frame_list)} frames for inspection.")
    print("\nControls:")
    print("  [Space] / [Enter] / [Right Arrow] : Next frame")
    print("  [b] / [Left Arrow]                : Previous frame")
    print("  [q] / [Esc]                       : Exit inspection\n")

    current_idx = 0
    window_name = "Frame Inspection (Press 'q' to quit, Space for next)"

    while 0 <= current_idx < len(frame_list):
        item = frame_list[current_idx]
        img = cv2.imread(str(item["path"]))

        if img is None:
            print(f"[ERROR] Could not load image: {item['path']}")
            current_idx += 1
            continue

        h, w = img.shape[:2]
        info_text = f"[{current_idx + 1}/{len(frame_list)}] {item['filename']} | Frame {item['index']} | t={item['timestamp']}s | {w}x{h}px"
        print(f"Viewing: {info_text}")

        try:
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            # Display scaled comfortably for 320x240 inspection (640x480 window)
            cv2.resizeWindow(window_name, max(640, w * 2), max(480, h * 2))
            cv2.imshow(window_name, img)

            key = cv2.waitKey(0) & 0xFF

            if key in (ord('q'), ord('Q'), 27):
                print("\nInspection ended by user.")
                break
            elif key in (ord('b'), ord('B'), 81, 2):
                if current_idx > 0:
                    current_idx -= 1
                else:
                    print("  (At the first frame)")
            else:
                current_idx += 1

        except cv2.error:
            print("\n[INFO] OpenCV GUI window cannot be opened in this environment (headless mode).")
            print("You can inspect the extracted JPEG images directly:")
            print(f"  Folder: {target_dir}")
            print("  Open them using VS Code file explorer or Windows Photos.")
            break

    try:
        cv2.destroyAllWindows()
    except Exception:
        pass


if __name__ == "__main__":
    main()
