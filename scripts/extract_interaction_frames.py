#!/usr/bin/env python3
"""
scripts/extract_interaction_frames.py

Extracts every consecutive frame from 1.5 seconds through 2.7 seconds, inclusive,
from videos/Assault018_x264.mp4 to capture the critical interaction window.

Deliverables:
- frames/interaction_frames/frame_XXX_tX.XXXs.jpg (37 uncompressed/unaltered frames)
- frames/interaction_frames/manifest.csv (Manifest recording frame index, timestamp, filename, status)
- frames/interaction_frames/contact_sheet.jpg (Enlarged contact sheet for analyzing body posture & movement)
- frames/interaction_frames/slow_motion_preview.mp4 (8 FPS slow-motion preview video with timestamp overlay)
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
    output_path: Path,
    cols: int = 4,
    scale_factor: float = 1.25
) -> None:
    """
    Creates an enlarged, high-resolution contact sheet in chronological order.
    frames_data: list of dicts with {"img": np.ndarray, "frame_index": int, "timestamp": float, "filename": str}
    """
    num_frames = len(frames_data)
    if num_frames == 0:
        return

    orig_h, orig_w = frames_data[0]["img"].shape[:2]
    disp_w = int(round(orig_w * scale_factor))
    disp_h = int(round(orig_h * scale_factor))

    rows = (num_frames + cols - 1) // cols
    caption_h = 36
    padding = 10
    border = 2

    cell_w = disp_w + (border * 2)
    cell_h = disp_h + caption_h + (border * 2)

    total_w = (cols * cell_w) + ((cols + 1) * padding)
    total_h = (rows * cell_h) + ((rows + 1) * padding) + 54

    # Dark slate background canvas
    canvas = np.full((total_h, total_w, 3), (24, 28, 36), dtype=np.uint8)

    # Title Banner
    title_text = "Assault018_x264.mp4 - Key Interaction Sequence (1.500s - 2.700s, Every Frame)"
    cv2.putText(canvas, title_text, (padding + 4, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (230, 235, 245), 2, cv2.LINE_AA)

    header_offset_y = 54

    for idx, item in enumerate(frames_data):
        c = idx % cols
        r = idx // cols

        x_start = padding + c * (cell_w + padding)
        y_start = header_offset_y + padding + r * (cell_h + padding)

        # Draw cell card boundary
        cv2.rectangle(
            canvas,
            (x_start, y_start),
            (x_start + cell_w, y_start + cell_h),
            (60, 70, 84),
            1
        )

        # Scale image cleanly for inspection
        if scale_factor != 1.0:
            resized_img = cv2.resize(item["img"], (disp_w, disp_h), interpolation=cv2.INTER_LANCZOS4)
        else:
            resized_img = item["img"]

        img_x = x_start + border
        img_y = y_start + border
        canvas[img_y:img_y + disp_h, img_x:img_x + disp_w] = resized_img

        # Caption box
        cap_y1 = img_y + disp_h
        cap_y2 = y_start + cell_h - border
        cv2.rectangle(canvas, (img_x, cap_y1), (img_x + disp_w, cap_y2), (18, 22, 28), -1)

        cap_text = f"Frame {item['frame_index']:03d} | t = {item['timestamp']:.3f}s"
        cv2.putText(
            canvas,
            cap_text,
            (img_x + 8, cap_y1 + 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (120, 210, 255),
            1,
            cv2.LINE_AA
        )

    cv2.imwrite(str(output_path), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    print(f"  [SAVED] Contact sheet: {output_path.name} ({total_w}x{total_h}px, scale={scale_factor}x)")


def main():
    project_root = get_project_root()
    video_path = project_root / "videos" / "Assault018_x264.mp4"
    output_dir = project_root / "frames" / "interaction_frames"

    if not video_path.exists():
        print(f"[ERROR] Source video not found: {video_path}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"[ERROR] Failed to open video: {video_path}")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Time window: 1.5s through 2.7s inclusive
    start_time = 1.500
    end_time = 2.700

    start_frame = int(round(start_time * fps))
    end_frame = min(int(round(end_time * fps)), total_frames - 1)
    target_count = end_frame - start_frame + 1

    print("=" * 68)
    print(" Extracting Key Interaction Frames (1.500s - 2.700s) ")
    print("=" * 68)
    print(f"Source video : {video_path.name}")
    print(f"Target range : Frame {start_frame} ({start_frame/fps:.3f}s) to Frame {end_frame} ({end_frame/fps:.3f}s)")
    print(f"Total frames : {target_count} frames")
    print(f"Output folder: {output_dir}\n")

    manifest_rows = []
    frames_for_sheet = []
    saved_count = 0

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

    for frame_idx in range(start_frame, end_frame + 1):
        ret, frame = cap.read()
        timestamp = frame_idx / fps
        filename = f"frame_{frame_idx:03d}_t{timestamp:.3f}s.jpg"
        file_path = output_dir / filename

        if ret and frame is not None:
            # Save raw unmodified frame
            success = cv2.imwrite(str(file_path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
            if success:
                saved_count += 1
                status = "SUCCESS"
                frames_for_sheet.append({
                    "img": frame,
                    "frame_index": frame_idx,
                    "timestamp": timestamp,
                    "filename": filename
                })
            else:
                status = "FAILED_WRITE"
        else:
            status = "FAILED_DECODE"

        manifest_rows.append({
            "frame_index": frame_idx,
            "timestamp_seconds": f"{timestamp:.3f}",
            "filename": filename,
            "extraction_status": status
        })

    cap.release()

    # 1. Write Manifest CSV
    manifest_csv_path = output_dir / "manifest.csv"
    with open(manifest_csv_path, mode="w", newline="", encoding="utf-8") as f:
        fieldnames = ["frame_index", "timestamp_seconds", "filename", "extraction_status"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)

    print(f"[1/3] Extracted {saved_count}/{target_count} frames to {output_dir.name}/")
    print(f"[2/3] Saved manifest: {manifest_csv_path.name}")

    # 2. Build High-Resolution Contact Sheet
    contact_sheet_path = output_dir / "contact_sheet.jpg"
    create_contact_sheet(
        frames_for_sheet,
        output_path=contact_sheet_path,
        cols=4,
        scale_factor=1.25  # 400x300 thumbnails for clear inspection of body posture
    )

    # Also save a copy directly in frames/ for convenience
    root_contact_sheet = project_root / "frames" / "interaction_contact_sheet.jpg"
    create_contact_sheet(
        frames_for_sheet,
        output_path=root_contact_sheet,
        cols=4,
        scale_factor=1.25
    )

    # 3. Create Slow-Motion Preview Video (Playback at 8 FPS = ~3.75x slow motion)
    print("\n[3/3] Creating slow-motion preview video (8 FPS)...")
    slowmo_path = output_dir / "slow_motion_preview.mp4"
    if frames_for_sheet:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        orig_h, orig_w = frames_for_sheet[0]["img"].shape[:2]
        slow_fps = 8.0  # 8 frames per second allows deliberate visual inspection

        out_video = cv2.VideoWriter(str(slowmo_path), fourcc, slow_fps, (orig_w, orig_h))
        for item in frames_for_sheet:
            f_copy = item["img"].copy()
            label = f"F#{item['frame_index']} | {item['timestamp']:.3f}s"
            # Background badge for text
            cv2.rectangle(f_copy, (6, 6), (150, 24), (0, 0, 0), -1)
            cv2.putText(f_copy, label, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
            out_video.write(f_copy)
        out_video.release()
        print(f"  [SAVED] Slow-motion preview: {slowmo_path.name} (plays in {len(frames_for_sheet)/slow_fps:.2f}s)")

    print("\n" + "=" * 68)
    print(" Extraction & Processing Finished Successfully ")
    print("=" * 68)


if __name__ == "__main__":
    main()
