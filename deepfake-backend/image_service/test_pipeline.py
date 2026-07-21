# test_pipeline.py
from pipeline_utils import estimate_blur_score, jpeg_blockiness_score, edge_inconsistency_score, quick_metadata_flags
from PIL import Image
import pathlib

SAMPLE = pathlib.Path(__file__).parent / "samples" / "test.jpg"

if not SAMPLE.exists():
    print("Put a test image at:", SAMPLE)
    raise SystemExit(1)

with open(SAMPLE, "rb") as f:
    b = f.read()

pil = Image.open(SAMPLE).convert("RGB")

print("blur_score:", estimate_blur_score(pil))
print("edge_inconsistency:", edge_inconsistency_score(pil))
print("blockiness:", jpeg_blockiness_score(b))
print("metadata_flags:", quick_metadata_flags(b))
