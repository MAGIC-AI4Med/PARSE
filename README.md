# PARSE

PARSE learns molecular representations of H&E images from spatial transcriptomics. It provides patch embeddings and gene expression predictions, with examples for spatial transcriptomics, protein prediction, cell-type deconvolution, and whole-slide expression prediction.

[Model and weights](https://huggingface.co/xusinuo/PARSE) · [Example data](https://huggingface.co/xusinuo/PARSE/tree/main/demo_data) · [Notebooks](notebooks)

## Quick start

### 1. Install and download

Use Python 3.10 and install the dependencies:

```bash
git clone https://github.com/SinuoXu/PARSE.git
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

The first three examples include processed targets and are downloaded automatically. Data sources are listed in the [data README](https://huggingface.co/xusinuo/PARSE/blob/main/demo_data/README.md). For TCGA, prepare RGB patches beforehand; see [Trident](https://github.com/mahmoodlab/TRIDENT) for whole-slide tiling. The notebook expects image pixels in the H5 file, rather than coordinates alone.

## File structure

Main files and local download folders:

```text
PARSE/
├── README.md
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
