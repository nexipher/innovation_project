from pathlib import Path
import shutil
from importlib.util import find_spec
base=Path('FakeShield-main/MFLM')
dst=Path('smoke/loc')
dst.mkdir(exist_ok=True)
for name in ['model','tools']:
 shutil.copytree(base/name,dst/name,dirs_exist_ok=True)
s=(base/'test.py').read_text()
s=s.replace('import gradio as gr','').replace('import random','import random\nrandom.seed(0)')
s=s[:s.index('from tools.markdown_utils')]+s[s.index('import os\nimport json'):]
s=s.replace('save_path = os.path.join(output_path, filename)','save_path = os.path.join(output_path, filename+".png")\n        print(filename,markdown_out)\n        if output_image is None:\n            print("NO_SEG")\n            continue')
s=s.replace("    output_ids, pred_masks = model.evaluate(", "    assert bboxes is None\n    output_ids, pred_masks = model.evaluate(")
(dst/'test.py').write_text(s)
p=dst/'model/llava/llava_with_region_arch.py'
s=p.read_text().replace('from model.layers import MLVLROIQueryModule','').replace('self.region_encoder = MLVLROIQueryModule(embed_dims=1024, out_dims=4096, num_levels=4)','self.region_encoder = None').replace('mlvl_reg_features = self.model.region_encoder(mlvl_reg_features, bboxes)','raise RuntimeError("no-box inference only")')
p.write_text(s)
src=Path('/root/fakeshield_envs/mflm/lib/python3.9/site-packages/transformers')
shutil.copytree(src,dst/'transformers',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
p=dst/'transformers/dependency_versions_table.py'
p.write_text(p.read_text().replace('!=0.11.3,<0.14','!=0.11.3,<0.16'))
