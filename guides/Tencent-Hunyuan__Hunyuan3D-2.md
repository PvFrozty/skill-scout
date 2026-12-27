---
repo: Tencent-Hunyuan/Hunyuan3D-2
slot: ai-3d-generation
checked: 2026-12-27
---
# Tencent-Hunyuan/Hunyuan3D-2

Good for: making 3D models from pictures on your own graphics card, where the licence allows it.

## Before you start

- **Licence:** it does not apply in the European Union, the United Kingdom or South Korea, for the tool or for what it makes. Don't use it for work made or sold there. Products with over 1 million monthly users need Tencent's permission.
- **Older version:** the last change was in October 2025, and its page points to Hunyuan3D-2.1. Read that version's licence too.
- **Graphics memory:** 6 GB for the shape, 16 GB with textures.

## Set up

1. Make a separate Python environment, outside the project, and install PyTorch for your card from pytorch.org.
2. Install it there:
   ```bash
   git clone https://github.com/Tencent-Hunyuan/Hunyuan3D-2
   cd Hunyuan3D-2
   pip install -r requirements.txt
   pip install -e .
   ```
3. Textures need two more parts that you compile. Follow "Install Requirements" on its page.

## First prompt

```
Make one 3D model from PICTURE.png with Hunyuan3D-2, shape only. Save it as GLB.
Tell me the triangle count and how much graphics memory it used before you make more.
```
