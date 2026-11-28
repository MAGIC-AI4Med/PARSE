"""Download PARSE weights and the 16-patch example from Hugging Face."""
from pathlib import Path
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parent
REVISION = "434b6ecfc3fd982112799d865e04c849a1bd4648"

if __name__ == "__main__":
    snapshot_download(
        repo_id="xusinuo/PARSE",
        revision=REVISION,
        local_dir=ROOT / "weights",
        allow_patterns=["parse.pt", "gene_embeddings.pt", "protein_head.pt", "example_data/*"],
    )
