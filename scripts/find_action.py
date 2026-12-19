#!/usr/bin/env python3
"""
scripts/find_action.py

Performs fine-grained temporal scanning of Assault018_x264.mp4 to identify
the exact time window of the interaction leading to the person being on the ground.

Key deliverables produced:
1. frames/coarse_scan.jpg       - Contact sheet sampled every 0.25 seconds across full video.
2. frames/action_scan_01.jpg    - Dense contact sheet sampled every 0.10 seconds across the action window
                                  (covering ~2s before to ~2s after the peak interaction: 0.2s to 4.2s).
3. frames/action_scan_manifest.csv - Full manifest of frames, indices, and timestamps in the dense scan.
4. frames/action_preview.mp4    - Short isolated video clip of the 0.2s - 4.5s interaction interval.

Preserves existing frames (frame_001.jpg through frame_010.jpg) and frame_manifest.csv.
"""

import csv
import sys
from pathlib import Path
import cv2
import numpy as np


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def create_contact_sheet(
    frames_data: list[dict],
    cols: int,
    sheet_title: str,
    output_path: Path
) -> None:
    """
    Assembles a list of frame dicts into an annotated contact sheet grid.
    frames_data items: {"img": np.ndarray, "frame_index": int, "timestamp": float}
    """
    num_frames = len(frames_data)
    if num_frames == 0:
        return

    rows = (num_frames + cols - 1) // cols
    frame_h, frame_w = frames_data[0]["img"].shape[:2]

    caption_h = 32
    padding = 8
    border = 2

    cell_w = frame_w + (border * 2)
    cell_h = frame_h + caption_h + (border * 2)

    total_w = (cols * cell_w) + ((cols + 1) * padding)
    total_h = (rows * cell_h) + ((rows + 1) * padding) + 46

    # Dark background canvas (BGR: 25, 30, 38)
    canvas = np.full((total_h, total_w, 3), (25, 30, 38), dtype=np.uint8)

    # Title header
    cv2.putText(
        canvas,
        sheet_title,
        (padding + 4, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (230, 235, 245),
        2,
        cv2.LINE_AA
    )

    header_offset_y = 46

    for idx, item in enumerate(frames_data):
        c = idx % cols
        r = idx // cols

        x_start = padding + c * (cell_w + padding)
        y_start = header_offset_y + padding + r * (cell_h + padding)

        # Cell border card
        cv2.rectangle(
            canvas,
            (x_start, y_start),
            (x_start + cell_w, y_start + cell_h),
            (65, 75, 88),
            1
        )

        # Place image
        img_x = x_start + border
        img_y = y_start + border
        canvas[img_y:img_y + frame_h, img_x:img_x + frame_w] = item["img"]

        # Caption box
        cap_y1 = img_y + frame_h
        cap_y2 = y_start + cell_h - border
        cv2.rectangle(
            canvas,
            (img_x, cap_y1),
            (img_x + frame_w, cap_y2),
            (18, 22, 28),
            -1
        )

        caption_text = f"t = {item['timestamp']:.2f}s | F#{item['frame_index']}"
        cv2.putText(
            canvas,
            caption_text,
            (img_x + 6, cap_y1 + 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (120, 210, 255),
            1,
            cv2.LINE_AA
        )

    cv2.imwrite(str(output_path), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    print(f"  [SAVED] {output_path.name} ({total_w}x{total_h}px, {num_frames} thumbnails)")


def main():
    project_root = get_project_root()
    video_path = project_root / "videos" / "Assault018_x264.mp4"
    frames_dir = project_root / "frames"

    if not video_path.exists():
        print(f"[ERROR] Video not found at: {video_path}")
        sys.exit(1)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"[ERROR] Could not open video: {video_path}")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    print("=" * 68)
    print(" Assault018_x264.mp4: Fine-Grained Temporal Action Search ")
    print("=" * 68)
    print(f"Video Info: {total_frames} frames | {fps:.2f} FPS | {duration:.2f} seconds")

    # -------------------------------------------------------------
    # Step 1: Coarse Scan (every 0.25 seconds across entire video)
    # -------------------------------------------------------------
    print("\n[Step 1] Generating Coarse Scan (0.25s intervals across full duration)...")
    coarse_frames = []
    t = 0.0
    while t < duration:
        frame_idx = min(int(round(t * fps)), total_frames - 1)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if ret and frame is not None:
            # Check for black EOF frame
            if frame.std() >= 0.5 or frame.max() >= 10:
                coarse_frames.append({
                    "img": frame,
                    "frame_index": frame_idx,
                    "timestamp": round(frame_idx / fps, 3)
                })
        t += 0.25

    coarse_sheet_path = frames_dir / "coarse_scan.jpg"
    create_contact_sheet(
        coarse_frames,
        cols=7,
        sheet_title="Assault018_x264.mp4 - Coarse Scan (Every 0.25s)",
        output_path=coarse_sheet_path
    )

    # -------------------------------------------------------------
    # Step 2: Dense Scan (0.10s interval covering 2s before & after peak)
    # -------------------------------------------------------------
    # The coarse scan and motion analysis show the interaction centers around t ~ 2.2s.
    # We sample 2.0s before (t = 0.20s) to 2.0s after (t = 4.20s) at 0.10s increments.
    dense_start_t = 0.20
    dense_end_t = 4.30
    dense_step_t = 0.10

    print(f"\n[Step 2] Generating Dense Action Scan ({dense_step_t}s intervals from {dense_start_t:.2f}s to {dense_end_t:.2f}s)...")
    dense_frames = []
    manifest_rows = []

    t = dense_start_t
    sub_id = 1
    while t <= dense_end_t and t < duration:
        frame_idx = min(int(round(t * fps)), total_frames - 1)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if ret and frame is not None:
            actual_t = round(frame_idx / fps, 3)
            dense_frames.append({
                "img": frame,
                "frame_index": frame_idx,
                "timestamp": actual_t
            })
            manifest_rows.append({
                "scan_id": f"dense_{sub_id:03d}",
                "frame_index": frame_idx,
                "timestamp_seconds": actual_t,
                "target_timestamp": round(t, 2),
                "width": frame.shape[1],
                "height": frame.shape[0]
            })
            sub_id += 1
        t += dense_step_t

    dense_sheet_path = frames_dir / "action_scan_01.jpg"
    create_contact_sheet(
        dense_frames,
        cols=7,
        sheet_title="Assault018_x264.mp4 - Dense Action Scan (Every 0.10s: 0.20s - 4.30s)",
        output_path=dense_sheet_path
    )

    # Save CSV manifest for dense scan
    dense_manifest_path = frames_dir / "action_scan_manifest.csv"
    with open(dense_manifest_path, mode="w", newline="", encoding="utf-8") as f:
        fieldnames = ["scan_id", "frame_index", "timestamp_seconds", "target_timestamp", "width", "height"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)
    print(f"  [SAVED] {dense_manifest_path.name} ({len(manifest_rows)} entries)")

    # -------------------------------------------------------------
    # Step 3: Create Short Preview Video of the Identified Interval
    # -------------------------------------------------------------
    print("\n[Step 3] Creating isolated preview video of the interaction interval...")
    preview_path = frames_dir / "action_preview.mp4"
    start_preview_frame = max(0, int(round(0.20 * fps)))
    end_preview_frame = min(total_frames - 1, int(round(4.50 * fps)))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_video = cv2.VideoWriter(str(preview_path), fourcc, fps, (frame_w, frame_h))

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_preview_frame)
    written_frames = 0
    for idx in range(start_preview_frame, end_preview_frame + 1):
        ret, frame = cap.read()
        if not ret:
            break
        # Stamp clean timestamp on preview video in top-left
        display_frame = frame.copy()
        current_t = idx / fps
        cv2.putText(
            display_frame,
            f"t={current_t:.2f}s (F#{idx})",
            (8, 18),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 255, 255),
            1,
            cv2.LINE_AA
        )
        out_video.write(display_frame)
        written_frames += 1

    out_video.release()
    cap.release()
    print(f"  [SAVED] {preview_path.name} ({written_frames} frames from t={start_preview_frame/fps:.2f}s to t={end_preview_frame/fps:.2f}s)")

    print("\n" + "=" * 68)
    print(" Action Search Completed Successfully ")
    print("=" * 68)


if __name__ == "__main__":
    main()
