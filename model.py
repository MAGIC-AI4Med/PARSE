"""Portable PARSE image inference. No training workspace or network required."""
from contextlib import nullcontext
from pathlib import Path
import hashlib
import json

import h5py
import numpy as np
import timm
import torch
from torch import nn
from torch.nn import functional as F
from torchvision import transforms
from PIL import Image


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


class VisualAdapter(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(768, 3072)
        self.fc2 = nn.Linear(3072, 768)
        self.out_norm = nn.LayerNorm(768)

    def forward(self, x):
        return self.out_norm(x + self.fc2(F.gelu(self.fc1(x))))


class ScalarHead(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(1536, 768)
        self.fc2 = nn.Linear(768, 256)
        self.fc3 = nn.Linear(256, 1)

    def forward(self, image, gene):
        hidden = F.gelu(self.fc1(torch.cat((image, gene), -1)))
        return self.fc3(F.gelu(self.fc2(hidden))).squeeze(-1)


class PARSE(nn.Module):
    def __init__(self, checkpoint=None):
        super().__init__()
        self.visual = timm.create_model('vit_large_patch16_224', pretrained=False,
                                       img_size=224, patch_size=16, init_values=1e-5, num_classes=0)
        self.visual_head = nn.Sequential(nn.Linear(1024, 768), nn.GELU(), nn.Linear(768, 768))
        self.adapter = VisualAdapter()
        self.expression_head = ScalarHead()
        if checkpoint is not None:
            self.load_checkpoint(checkpoint)
        self.eval().requires_grad_(False)

    def load_checkpoint(self, checkpoint):
        payload = torch.load(checkpoint, map_location='cpu', weights_only=False)
        state = payload['shadow_state']
        for module, prefix in [(self.visual, 'model.visual.'), (self.visual_head, 'model.visual_head.'),
                               (self.adapter, 'visual_mlp_head.'),
                               (self.expression_head, 'expression_prediction_mlp.')]:
            subset = {k[len(prefix):]: v for k, v in state.items() if k.startswith(prefix)}
            # KEEP called LayerScale.gamma "weight"; only the name differs.
            if module is self.visual:
                subset = {k.replace('.ls1.weight', '.ls1.gamma').replace('.ls2.weight', '.ls2.gamma'): v
                          for k, v in subset.items()}
            module.load_state_dict(subset, strict=True)

    def encode_image(self, x):
        keep = F.normalize(self.visual_head(self.visual(x)), dim=-1)
        return self.adapter(keep).float()


def transform():
    return transforms.Compose([transforms.Resize(224, interpolation=transforms.InterpolationMode.BICUBIC),
                               transforms.CenterCrop(224), transforms.ToTensor(),
                               transforms.Normalize((.485, .456, .406), (.229, .224, .225))])


def load_gene_embeddings(path, names):
    """Select released gene vectors in the requested order; this is not a text encoder."""
    table = torch.load(path, map_location='cpu', weights_only=True)
    index = {name: i for i, name in enumerate(table['genes'])}
    return F.normalize(table['embeddings'][[index[name] for name in names]].float(), dim=-1)


def amp(device):
    return torch.autocast('cuda', dtype=torch.float16) if torch.device(device).type == 'cuda' else nullcontext()


def protein_transform(images, device):
    """Exact tensor bicubic path used for the original ORION fold features."""
    batch = torch.from_numpy(images).permute(0, 3, 1, 2).contiguous()
    batch = batch.to(device=device, dtype=torch.float32).contiguous(memory_format=torch.channels_last).div_(255.)
    height, width = batch.shape[-2:]
    scale = 224 / min(height, width)
    size = (round(height*scale), round(width*scale))
    if size != (height, width):
        batch = F.interpolate(batch, size=size, mode='bicubic', align_corners=False)
    top, left = (size[0]-224)//2, (size[1]-224)//2
    batch = batch[:, :, top:top+224, left:left+224]
    mean = torch.tensor((.485,.456,.406), device=device).view(1,3,1,1)
    std = torch.tensor((.229,.224,.225), device=device).view(1,3,1,1)
    return batch.sub_(mean).div_(std)


@torch.inference_mode()
def extract(model, patch_h5, device, batch_size=16, preprocessing='pil'):
    preprocess = transform()
    chunks = []
    with h5py.File(patch_h5, 'r') as h:
        if 'img' not in h or h['img'].dtype != np.uint8 or h['img'].ndim != 4 or h['img'].shape[-1] != 3:
            raise ValueError('patch.h5 requires uint8 RGB img[N,H,W,3]')
        ids = h['patch_id'].asstr()[:]
        if len(ids) != len(h['img']) or len(set(ids)) != len(ids) or not len(ids):
            raise ValueError('Invalid patch IDs')
        for start in range(0, len(ids), batch_size):
            raw = h['img'][start:start+batch_size]
            batch = protein_transform(raw, device) if preprocessing == 'protein_tensor' else torch.stack([preprocess(Image.fromarray(x)) for x in raw]).to(device)
            with amp(device):
                chunks.append(model.encode_image(batch).cpu())
            if start == 0 or start // batch_size % 20 == 0:
                print(f'Encoded {min(start+batch_size, len(ids))}/{len(ids)} patches', flush=True)
    values = torch.cat(chunks)
    if not torch.isfinite(values).all():
        raise ValueError('Nonfinite image embedding')
    return values, ids


@torch.inference_mode()
def predict_grid(head, images, genes, device, use_amp=True):
    # Plain patch batches, then one marker at a time. No flattened pair indices.
    rows = []
    for start in range(0, len(images), 64):
        image = images[start:start+64].to(device)
        columns = []
        for gene in genes:
            repeated_gene = gene.to(device).expand(len(image), -1)
            with amp(device) if use_amp else nullcontext():
                value = head(image, repeated_gene)
            columns.append(value.float().cpu())
        rows.append(torch.stack(columns, dim=1))
    return torch.cat(rows).numpy()


def pcc(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    if len(y) < 2 or y.std() == 0 or p.std() == 0:
        return None
    return float(np.corrcoef(y, p)[0, 1])
