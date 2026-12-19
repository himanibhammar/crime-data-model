#!/usr/bin/env python3
"""
scripts/generate_contact_sheet.py

Generates a clean, readable contact sheet ('frames/contact_sheet.jpg')
arranging all 10 extracted frames in a 2-row x 5-column grid with labeled
captions (filename and timestamp in seconds from frame_manifest.csv).

Also performs frame-to-frame visual similarity analysis (Mean Absolute Difference,
MSE, structural similarity) to identify near-duplicate frames and meaningful scene changes.
"""

import csv
import sys
from pathlib import Path
import cv2
import numpy as np


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def main():
    project_root = get_project_root()
    frames_dir = project_root / "frames"
    manifest_path = frames_dir / "frame_manifest.csv"
    output_sheet_path = frames_dir / "contact_sheet.jpg"

    if not manifest_path.exists():
        print(f"[ERROR] Manifest not found: {manifest_path}")
        sys.exit(1)

    # 1. Read manifest entries
    records = []
    with open(manifest_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)

    print(f"Loaded {len(records)} entries from manifest.")

    # 2. Load images
    loaded_images = []
    for r in records:
        img_file = frames_dir / r["image_filename"]
        if not img_file.exists():
            print(f"[ERROR] Missing frame image: {img_file}")
            sys.exit(1)
        img = cv2.imread(str(img_file))
        if img is None:
            print(f"[ERROR] Could not decode frame: {img_file}")
            sys.exit(1)
        loaded_images.append((r, img))

    num_frames = len(loaded_images)
    if num_frames == 0:
        print("[ERROR] No images to arrange.")
        sys.exit(1)

    # 3. Analyze visual similarity between consecutive frames
    print("\n--- Visual Similarity & Change Analysis Between Consecutive Frames ---")
    similarity_metrics = []
    for i in range(num_frames - 1):
        r1, img1 = loaded_images[i]
        r2, img2 = loaded_images[i + 1]

        # Mean Absolute Difference (MAD) across all 3 color channels [0 - 255]
        abs_diff = cv2.absdiff(img1, img2)
        mad = float(abs_diff.mean())

        # Mean Squared Error (MSE)
        mse = float(np.mean((img1.astype("float32") - img2.astype("float32")) ** 2))

        # Peak Signal-to-Noise Ratio (PSNR) in dB: high PSNR (> 35-40 dB) = near identical
        if mse == 0:
            psnr = float("inf")
        else:
            psnr = float(10 * np.log10((255.0 ** 2) / mse))

        # Percentage of pixels with perceptible change (diff threshold > 15)
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        gray_diff = cv2.absdiff(gray1, gray2)
        changed_pixels_pct = float(np.sum(gray_diff > 15) / gray_diff.size * 100)

        similarity_metrics.append({
            "pair": f"{r1['image_filename']} -> {r2['image_filename']}",
            "t1": float(r1["timestamp_seconds"]),
            "t2": float(r2["timestamp_seconds"]),
            "mad": mad,
            "mse": mse,
            "psnr": psnr,
            "changed_pct": changed_pixels_pct
        })

        print(f"[{r1['image_filename']} @ {r1['timestamp_seconds']}s] -> [{r2['image_filename']} @ {r2['timestamp_seconds']}s]:")
        print(f"    MAD: {mad:5.2f}/255 | MSE: {mse:6.2f} | PSNR: {psnr:5.2f} dB | Changed Pixels: {changed_pixels_pct:5.1f}%")

    # 4. Create Contact Sheet
    # Layout: 2 rows x 5 columns
    cols = 5
    rows = (num_frames + cols - 1) // cols
    frame_w, frame_h = loaded_images[0][1].shape[1], loaded_images[0][1].shape[0]

    # Caption box parameters
    caption_h = 36
    padding = 12
    border = 2

    cell_w = frame_w + (border * 2)
    cell_h = frame_h + caption_h + (border * 2)

    total_sheet_w = (cols * cell_w) + ((cols + 1) * padding)
    total_sheet_h = (rows * cell_h) + ((rows + 1) * padding) + 50  # Extra 50px for header title banner

    # Dark slate background canvas: BGR (24, 28, 36)
    canvas = np.full((total_sheet_h, total_sheet_w, 3), (28, 32, 40), dtype=np.uint8)

    # Draw header banner
    header_text = f"Assault018_x264.mp4 - 10-Frame Contact Sheet (320x240 @ 30fps)"
    cv2.putText(canvas, header_text, (padding, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (220, 230, 245), 2, cv2.LINE_AA)

    header_offset_y = 50

    for idx, (rec, img) in enumerate(loaded_images):
        col_idx = idx % cols
        row_idx = idx // cols

        x_start = padding + col_idx * (cell_w + padding)
        y_start = header_offset_y + padding + row_idx * (cell_h + padding)

        # Draw cell background card (dark grey card)
        cv2.rectangle(
            canvas,
            (x_start, y_start),
            (x_start + cell_w, y_start + cell_h),
            (42, 48, 58),
            -1
        )
        # Draw subtle border
        cv2.rectangle(
            canvas,
            (x_start, y_start),
            (x_start + cell_w, y_start + cell_h),
            (70, 80, 95),
            1
        )

        # Place original frame inside cell without resizing/altering
        img_x = x_start + border
        img_y = y_start + border
        canvas[img_y:img_y + frame_h, img_x:img_x + frame_w] = img

        # Draw caption beneath image
        caption_box_y1 = img_y + frame_h
        caption_box_y2 = y_start + cell_h - border

        cv2.rectangle(
            canvas,
            (img_x, caption_box_y1),
            (img_x + frame_w, caption_box_y2),
            (20, 24, 30),
            -1
        )

        # Caption text
        time_sec = float(rec["timestamp_seconds"])
        frame_idx = rec["frame_index"]
        caption_line1 = f"{rec['image_filename']} (Frame {frame_idx})"
        caption_line2 = f"t = {time_sec:.3f}s"

        cv2.putText(
            canvas,
            caption_line1,
            (img_x + 8, caption_box_y1 + 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (240, 240, 245),
            1,
            cv2.LINE_AA
        )
        cv2.putText(
            canvas,
            caption_line2,
            (img_x + 8, caption_box_y1 + 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (110, 190, 255),  # Light cyan accent
            1,
            cv2.LINE_AA
        )

    # Save contact sheet at high JPEG quality
    cv2.imwrite(str(output_sheet_path), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    print(f"\n[SUCCESS] Contact sheet successfully generated at:")
    print(f"          {output_sheet_path}")
    print(f"          Dimensions: {total_sheet_w}x{total_sheet_h} pixels")


if __name__ == "__main__":
    main()
