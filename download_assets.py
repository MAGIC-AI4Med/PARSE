"""Download PARSE weights, the small example, and three task datasets."""
from pathlib import Path
from shutil import copyfile
from huggingface_hub import hf_hub_download, snapshot_download

ROOT = Path(__file__).resolve().parent
REVISION = "14362ea2e0dd1f32b7d42e073bbf8b7a5708bf07"

if __name__ == "__main__":
    snapshot_download(
        repo_id="xusinuo/PARSE",
        revision=REVISION,
        local_dir=ROOT / "weights",
        allow_patterns=["parse.pt", "gene_embeddings.pt", "protein_head.pt", "example_data/*"],
    )
    for task in ["st", "protein", "composition"]:
        destination = ROOT / "data" / task
        destination.mkdir(parents=True, exist_ok=True)
        filenames = ["patch.h5", "targets.npz", "config.json"]
        if task == "composition":
            filenames.append("prototypes.pt")
        for name in filenames:
            cached = hf_hub_download(
                repo_id="xusinuo/PARSE", revision=REVISION,
                filename=f"demo_data/{task}/{name}",
            )
            copyfile(cached, destination / name)
