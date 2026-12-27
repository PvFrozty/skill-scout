---
repo: VAST-AI-Research/SkinTokens
slot: ai-auto-rigging
checked: 2026-12-27
---
# VAST-AI-Research/SkinTokens

Good for: giving many characters or creatures a skeleton and skin weights without rigging each by hand.

## Before you start

- **Try the online demo first.** The repo links a Hugging Face Space: upload a model and get it back rigged, with nothing to install. Don't upload a client's model without their permission.
- **Needs** an NVIDIA card with at least 14 GB of memory, CUDA 12.1+ and Python 3.11. It doesn't run on a Mac. With 8 to 13 GB, see `guide.py VAST-AI-Research/UniRig`.
- **Check every result.** Look at shoulders, hips and hands in motion before you animate.

## Set up

1. Outside the project:
   ```bash
   git clone https://github.com/VAST-AI-Research/SkinTokens.git
   cd SkinTokens
   uv venv --python 3.11
   source .venv/bin/activate
   uv pip install torch==2.7.0 torchvision==0.22.0 torchaudio==2.7.0 --index-url https://download.pytorch.org/whl/cu128
   uv pip install -r requirements.txt
   uv pip install flash-attn --no-build-isolation
   python download.py --model
   ```
   On Windows, `.venv\Scripts\activate` replaces the `source` line. Change `cu128` to match your driver.
2. Rig one model and keep its texture and size:
   ```bash
   python demo.py --input MODEL.glb --output MODEL-rigged.glb --use_transfer
   ```

## First prompt

```
Rig MODEL.glb with SkinTokens and keep the original. Import the result into Blender,
bend each elbow, knee and shoulder, and show me where the skin breaks.
```
