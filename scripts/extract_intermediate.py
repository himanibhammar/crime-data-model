import cv2
from pathlib import Path

# Automatically locate the project root directory
script_dir = Path(__file__).resolve().parent
if script_dir.name == "scripts":
    PROJECT_ROOT = script_dir.parent
elif (script_dir / "videos").exists():
    PROJECT_ROOT = script_dir
else:
    PROJECT_ROOT = Path.cwd()

# Locate video file robustly regardless of current working directory
candidate_paths = [
    PROJECT_ROOT / "videos" / "Assault018_x264.mp4",
    script_dir / "videos" / "Assault018_x264.mp4",
    Path("videos/Assault018_x264.mp4").resolve()
]
VIDEO_PATH = next((p for p in candidate_paths if p.exists()), candidate_paths[0])

# Destination folder for intermediate frames
OUTPUT_DIR = PROJECT_ROOT / "intermediate_frames"

START_FRAME = 54
END_FRAME = 80

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise FileNotFoundError(
        f"Could not open video: {VIDEO_PATH.resolve()}"
    )

fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
print(f"Video source: {VIDEO_PATH.resolve()}")
print(f"Output directory: {OUTPUT_DIR.resolve()}")
print(f"Video FPS: {fps}")
print(f"Extracting frames {START_FRAME} to {END_FRAME} ({END_FRAME - START_FRAME + 1} frames total)...")

for frame_number in range(START_FRAME, END_FRAME + 1):
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    success, frame = cap.read()

    if not success:
        print(f"Could not read frame {frame_number}")
        continue

    timestamp = frame_number / fps
    filename = (
        f"frame_{frame_number:03d}_"
        f"t{timestamp:.3f}s.jpg"
    )

    output_path = OUTPUT_DIR / filename
    cv2.imwrite(str(output_path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 95])

    print(f"Saved: {output_path.name} (t={timestamp:.3f}s)")

cap.release()
print("\nExtraction complete.")
