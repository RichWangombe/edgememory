"""
Utility to export the SBERT model to ONNX for CPU-first inference.

This is an optional helper. In production you might prebuild an ONNX model
and load it via onnxruntime. For MVP, we keep SBERT PyTorch default.
"""

import argparse
from sentence_transformers import SentenceTransformer


def export(model_name: str, out_path: str):
    model = SentenceTransformer(model_name)
    # Minimal example: export the Transformer to ONNX would require tracing; skipped here.
    # Placeholder to show where ONNX conversion would occur.
    with open(out_path, "w") as f:
        f.write("ONNX model export placeholder for " + model_name)
    print("Wrote:", out_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2")
    ap.add_argument("--out", default="/tmp/model.onnx")
    args = ap.parse_args()
    export(args.model, args.out)
