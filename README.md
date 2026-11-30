<h1 align="center">🧬 PARSE</h1>

<p align="center"><strong>Connecting histopathology with molecular profiles</strong></p>
<p align="center">Spatial gene expression · Protein prediction · Cell-type deconvolution</p>

<p align="center">
  <a href="https://huggingface.co/xusinuo/PARSE"><img src="https://img.shields.io/badge/Hugging_Face-PARSE-FFD21E?style=for-the-badge&amp;logo=huggingface&amp;logoColor=FFD21E" alt="Hugging Face — PARSE model and weights"></a>
  <a href="https://huggingface.co/xusinuo/PARSE/tree/main/demo_data"><img src="https://img.shields.io/badge/Example_Data-Hugging_Face-3B82F6?style=for-the-badge&amp;logo=huggingface&amp;logoColor=white" alt="Download example data"></a>
  <a href="notebooks"><img src="https://img.shields.io/badge/Jupyter-Notebooks-F37726?style=for-the-badge&amp;logo=jupyter&amp;logoColor=white" alt="Jupyter notebook walkthroughs"></a>
</p>

<p align="center">
  <a href="https://huggingface.co/xusinuo/PARSE"><strong>🤗 Download PARSE on Hugging Face</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/MAGIC-AI4Med/PARSE">GitHub</a>
  &nbsp;·&nbsp;
  <a href="LICENSE">MIT License</a>
</p>

---

PARSE learns molecular representations of H&E images from spatial transcriptomics. It provides patch embeddings and gene expression predictions, with examples for spatial transcriptomics, protein prediction, cell-type deconvolution, and whole-slide expression prediction.

## Quick start

### 1. Install and download

Use Python 3.10 and install the dependencies:

```bash
git clone https://github.com/MAGIC-AI4Med/PARSE.git
cd PARSE
pip install -r requirements.txt
python download_assets.py
```

The downloader places model weights in `weights/` and the ST, protein, and deconvolution examples in `data/`. If the Hugging Face repository is private, run `hf auth login` with an authorized account before downloading.

### 2. Load PARSE

Run the following from the repository root:

```python
import torch
from model import PARSE, extract, load_gene_embeddings, predict_grid

device = "cuda" if torch.cuda.is_available() else "cpu"
model = PARSE("weights/parse.pt").to(device).eval()
```

### 3. Predict gene expression

Use the included H&E patches and select genes from the [15,032-gene vocabulary](vocab.tsv):

```python
import pandas as pd

markers = ["COL1A2", "IGHA1", "FABP4"]
features, patch_ids = extract(model, "weights/example_data/patch.h5", device)
genes = load_gene_embeddings("weights/gene_embeddings.pt", markers)
predictions = predict_grid(model.expression_head, features, genes, device)

results = pd.DataFrame(predictions, columns=markers)
results.insert(0, "patch_id", patch_ids)
results.to_csv("predictions.csv", index=False)
```

`features` contains one 768-dimensional embedding per patch. The CSV contains one row per patch and one prediction per selected gene.

You can also run the example directly:

```bash
python example.py --output predictions.csv
```

For your own images, replace the input path and gene names:

```bash
python example.py --patch-h5 patch.h5 --genes ESR1 ERBB2 MKI67 --output predictions.csv
```

Each `patch.h5` must contain RGB images in `img` (`uint8`, shape `[N, H, W, 3]`) and matching string identifiers in `patch_id` (`[N]`). For the Hugging Face `AutoModel` interface, see the [model card](https://huggingface.co/xusinuo/PARSE#usage).

## Notebooks

Run `jupyter lab` from the repository root and open a notebook:

| Task | Notebook | Included example |
|---|---|---|
| Spatial gene expression | [01_st.ipynb](notebooks/01_st.ipynb) | 128 H&E patches and three marker genes |
| Protein prediction | [02_protein.ipynb](notebooks/02_protein.ipynb) | 128 H&E patches, three protein markers, and a fine-tuned head |
| Cell-type deconvolution | [03_composition.ipynb](notebooks/03_composition.ipynb) | One complete Kidney sample with 2,747 patches and six cell types |
| Whole-slide expression | [04_tcga.ipynb](notebooks/04_tcga.ipynb) | Your own TCGA `patch.h5` |

**The [demo_data folder on Hugging Face](https://huggingface.co/xusinuo/PARSE/tree/main/demo_data) provides the inputs and processed ground-truth labels used by this GitHub repository's ST, protein, and cell-type deconvolution evaluation notebooks.** These datasets are hosted on Hugging Face and are not included when cloning this repository.

Before running the notebooks, download the weights and demo data from the repository root:

```bash
python download_assets.py
```

The script places `demo_data/st/`, `demo_data/protein/`, and `demo_data/composition/` into the corresponding local `data/` folders. Each contains `patch.h5`, `targets.npz`, and `config.json`; deconvolution also includes `prototypes.pt`. The separate HF `example_data/` folder contains the small model-loading example. Data sources are listed in the [data README](https://huggingface.co/xusinuo/PARSE/blob/main/demo_data/README.md).

For TCGA, prepare RGB patches beforehand; see [Trident](https://github.com/mahmoodlab/TRIDENT) for whole-slide tiling. The notebook expects image pixels in the H5 file, rather than coordinates alone.

## File structure

Main files and local download folders:

```text
PARSE/
├── README.md
├── LICENSE                  # MIT License
├── requirements.txt
├── model.py                 # PARSE and image preprocessing
├── example.py               # Gene expression prediction
├── download_assets.py       # Download weights and example data
├── vocab.tsv                # 15,032 gene symbols and full names
├── gene_descriptions.tsv    # Gene descriptions and their sources
├── notebooks/
│   ├── 01_st.ipynb
│   ├── 02_protein.ipynb
│   ├── 03_composition.ipynb
│   └── 04_tcga.ipynb
├── weights/                 # Downloaded from Hugging Face
│   ├── parse.pt
│   ├── gene_embeddings.pt
│   ├── protein_head.pt
│   └── example_data/
└── data/                    # Downloaded from Hugging Face
    ├── st/
    ├── protein/
    └── composition/
```

[Gene descriptions](gene_descriptions.tsv) provide the full name, functional description, and selected source for each vocabulary gene. Sources include NCBI, UniProt, Gene Ontology, and Reactome; entries without a functional description are marked `name_only`.

PARSE builds on [KEEP](https://huggingface.co/Astaxanthin/KEEP).

## License

PARSE code and released model weights are licensed under the [MIT License](LICENSE).
Copyright © 2026 MAGIC: Medical Artificial General Intelligence Consortium.

KEEP-derived components retain their [original MIT notice](THIRD_PARTY_NOTICES.md). Third-party example data and gene annotations remain subject to their respective source licenses and terms; they are not relicensed by PARSE.
