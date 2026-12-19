# Faster repeat setup on Colab (and Kaggle)

A Colab session forgets everything when it ends. Without a cache, every session downloads
Blender, the NVIDIA GL libraries, apt packages, pip packages and the TripoSG weights again.
With `CARTOON_CACHE` pointing at a folder that survives, the first session fills it and later
sessions copy from it. Checksums are still verified every time.

Not measured yet: IKri/Muse, write the setup time of the first and the second session
in the report.

## Colab: cache on Google Drive
Cell 1 (Python, asks for Drive permission once per session):
```python
from google.colab import drive
drive.mount('/content/drive')
```
Cell 2:
```bash
%%bash
export CARTOON_CACHE=/content/drive/MyDrive/cartoon_cache
cd /content
[ -d cartoon ] || git clone -q -b ai-mesh-import https://github.com/tanvirnextzen-web/ai-3d-cartoon-tools.git cartoon
bash cartoon/kaggle/setup_blender.sh
bash cartoon/kaggle/setup_triposg.sh      # only for the AI 3D route
```
`%%bash` cells don't keep variables: set `CARTOON_CACHE` again in every cell that needs it,
or use `import os; os.environ['CARTOON_CACHE'] = '/content/drive/MyDrive/cartoon_cache'`
in a Python cell once.

What goes in the cache:
| folder | what |
|---|---|
| `dl/` | Blender, Node and NVIDIA installer files |
| `apt/` | apt .deb packages |
| `pip/` | pip downloads |
| `triposg_weights/` | TripoSG model weights |
| `triposg_commit.txt` | the TripoSG commit in use, so every session uses the same code |

Check its size with `du -sh /content/drive/MyDrive/cartoon_cache/*`: free Google Drive is
15 GB in total.

## Kaggle: cache as a private Dataset
Kaggle input Datasets are read-only, which works: the scripts copy from them and skip writing.
1. Once, in a Colab or Kaggle session with the cache filled, zip the cache folder and upload
   it as a **private** Kaggle Dataset (for example `cartoon-cache`).
2. Add the Dataset to the notebook, then:
   `CARTOON_CACHE=/kaggle/input/cartoon-cache bash kaggle/setup_blender.sh`

## Rules
- The cache holds only public downloads (Blender, drivers, packages, MIT model weights).
  Never put tokens, passwords, character models or episode files in it.
- To update a cached file (new Blender, newer TripoSG), delete it from the cache, or set
  `TRIPOSG_COMMIT`. If a checksum fails, delete that file from `dl/` and run again.
- Kaggle stays experiment-only (plan rule 2).
