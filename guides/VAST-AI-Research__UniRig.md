---
repo: VAST-AI-Research/UniRig
slot: ai-auto-rigging
checked: 2026-12-27
---
# VAST-AI-Research/UniRig

Good for: automatic rigging on an NVIDIA card with 8 to 13 GB of memory. With 14 GB or more, use SkinTokens, its successor.

## Before you start

- **Replaced:** its own page now sends people to SkinTokens (last change June 2026).
- **Hard install:** some parts must match your exact PyTorch and CUDA versions.
- **The skeleton decides the result.** Fix a wrong skeleton by hand before you make the skin weights.

## Set up

1. Outside the project, with conda:
   ```bash
   git clone https://github.com/VAST-AI-Research/UniRig
   cd UniRig
   conda create -n UniRig python=3.11
   conda activate UniRig
   python -m pip install torch torchvision
   python -m pip install -r requirements.txt
   ```
2. Install `spconv`, `torch_scatter`, `torch_cluster` and `numpy==1.26.4` for your versions, as step 4 of its Installation section shows.
3. Make the skeleton first:
   ```bash
   bash launch/inference/generate_skeleton.sh --input MODEL.glb --output MODEL-skeleton.fbx
   ```

## First prompt

```
Make only the skeleton for MODEL.glb with UniRig. Show it over the model from the front and side,
and list bones that look wrong. Stop there, before the skin weights.
```
