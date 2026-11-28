"""Predict three marker genes for the included real ST patches."""
import argparse
from pathlib import Path

import pandas as pd
import torch
from model import PARSE, extract, load_gene_embeddings, predict_grid


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patch-h5", type=Path, default=root / "weights/example_data/patch.h5")
    parser.add_argument("--genes", nargs="+", default=["COL1A2", "IGHA1", "FABP4"])
    parser.add_argument("--output", type=Path, default=Path("predictions.csv"))
    args = parser.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    model = PARSE(root / "weights/parse.pt").to(device)
    features, patch_ids = extract(model, args.patch_h5, device)
    genes = load_gene_embeddings(root / "weights/gene_embeddings.pt", args.genes)
    predictions = predict_grid(model.expression_head, features, genes, device)
    frame = pd.DataFrame(predictions, columns=args.genes)
    frame.insert(0, "patch_id", patch_ids)
    frame.to_csv(args.output, index=False)
    print(f"Saved {len(frame)} patch predictions to {args.output}")


if __name__ == "__main__":
    main()
