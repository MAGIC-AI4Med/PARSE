# PARSE

PARSE learns molecular representations of H&E images from spatial transcriptomics. This repository provides four downstream examples, the 15,032-gene vocabulary, and the gene functional descriptions used by the model.

[Hugging Face model](https://huggingface.co/xusinuo/PARSE) · [Gene vocabulary](vocab.tsv) · [Gene descriptions and sources](gene_descriptions.tsv)

## Quick start

Python 3.10 was used for validation.

```bash
git clone https://github.com/SinuoXu/PARSE.git
cd PARSE
pip install -r requirements.txt
python download_assets.py
python example.py --output predictions.csv
```

The downloader retrieves `parse.pt`, cached gene embeddings, the fine-tuned protein head, the 16-patch quick-start example and all three task datasets from Hugging Face. For a private repository, first run `hf auth login` using an account with access. The example predicts COL1A2, IGHA1 and FABP4 and saves a CSV.

For your own images:

```bash
python example.py --patch-h5 patch.h5 --genes ESR1 ERBB2 MKI67 --output predictions.csv
```

The H5 input contains RGB `img[N,H,W,3]` arrays (`uint8`) and string `patch_id[N]` values. Model definitions and image preprocessing are shared in `model.py`. The [HF model card](https://huggingface.co/xusinuo/PARSE#usage) also provides an `AutoModel` interface.

## Notebooks

Run `jupyter lab` from the repository root. Prediction, optimization and evaluation steps are written in each notebook.

| Task | Notebook | Example |
|---|---|---|
| Spatial gene expression | [01_st.ipynb](notebooks/01_st.ipynb) | 128 breast patches, three marker genes |
| Protein prediction | [02_protein.ipynb](notebooks/02_protein.ipynb) | 128 ORION CRC09 patches, three markers, supplied fine-tuned head |
| Cell-type deconvolution | [03_composition.ipynb](notebooks/03_composition.ipynb) | Complete Kidney dataset: 2,747 patches and six cell types |
| TCGA slide expression | [04_tcga.ipynb](notebooks/04_tcga.ipynb) | Prepared RGB patches, averaged expression predictions |

Results are saved under `outputs/notebooks/`: prediction CSVs and metrics for ST/protein/deconvolution, plus the fitted mapping for deconvolution; TCGA saves slide expression. Plots are displayed inline. [Original evaluation results](original_metrics.csv) are provided separately.

## Demo data

The [ST, protein and Kidney demo data](https://huggingface.co/xusinuo/PARSE/tree/main/demo_data) are hosted with the model on Hugging Face (about 415 MiB total). `python download_assets.py` places them directly in the notebook input folders below. For a manual download, copy each task folder from `demo_data/` into the code repository's `data/` directory:

```text
data/st/              patch.h5, targets.npz, config.json
data/protein/         patch.h5, targets.npz, config.json
data/composition/     patch.h5, targets.npz, config.json, prototypes.pt
```

Targets contain `truth`, `names` and `patch_id` in the same row order as the H5. ST labels are QC-normalized log1p expression. Protein labels are patch means of per-cell `log1p(max(IF intensity, 0))`; predictions use the supplied head's saved scaling. Composition labels are six cell-type fractions after excluding Other and renormalizing.

Sources: ST [S-BIAD3080](https://www.ebi.ac.uk/biostudies/bioimages/studies/S-BIAD3080) / [GSE351843](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE351843); protein [ORION-CRC](https://github.com/labsyspharm/orion-crc/blob/main/datarelease-README.md); composition [STHELAR 20x](https://huggingface.co/datasets/FelicieGS/STHELAR_20x) / [S-BIAD2146](https://www.ebi.ac.uk/biostudies/bioimages/studies/S-BIAD2146). ST/protein examples are curated demonstrations; Kidney retains the full evaluation dataset.

TCGA uses your own RGB `patch.h5`. See [Trident](https://github.com/mahmoodlab/TRIDENT) for tiling; coordinate-only H5 files must first be converted to RGB patches. Example TCGA-AC-A3W5 sources: [H&E slide](https://portal.gdc.cancer.gov/files/0fa12edb-9b16-4ba2-ae3c-929b93d5dcb8) and [bulk RNA](https://portal.gdc.cancer.gov/files/5e863e9f-1449-4a38-ac00-cfd7c21ba6e2). No TCGA images are bundled.

## Metrics

ST/protein report per-marker Pearson correlation across patches. Deconvolution fits a Tangram-style mapping with PARSE frozen (1,000 Adam steps, learning rate 0.01, seed 42; reconstruction MSE minus 0.0005 times entropy). It reports **patch-wise PCC** across classes with predictions rounded to three decimals, and **high-abundance AP** using raw predictions and positives strictly above each class's 75th target percentile. The exact metric computation is included in the notebook. TCGA reports mean patch predictions; a single slide does not provide a cohort accuracy score.

## Gene tables

- [vocab.tsv](vocab.tsv): 15,032 gene symbols and their full names, in the same order as the cached gene embeddings.
- [gene_descriptions.tsv](gene_descriptions.tsv): the corresponding `gene_symbol`, `full_name`, functional `description` and selected `source` for every gene.

Descriptions use the first available field in this order: NCBI summary, UniProt function comment, GO biological process, GO molecular function, Reactome pathways. Whitespace is normalized. For 203 genes without a functional description, `description` is empty and `source` is `name_only`; their name is retained. These entries have not been filled with generated descriptions.

The frozen GO ontology reports release `2026-03-25`. NCBI, UniProt and Reactome snapshot release identifiers were not recorded. The tables preserve the frozen inputs rather than replacing them with current database contents.

PARSE builds on [KEEP](https://huggingface.co/Astaxanthin/KEEP). Third-party data and annotations retain their upstream usage conditions. This release provides downstream inference examples, not the complete pretraining pipeline.
