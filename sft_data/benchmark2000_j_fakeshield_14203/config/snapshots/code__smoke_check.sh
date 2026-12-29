set -e
cd /root/autodl-tmp/external_eval/fakeshield
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 OMP_NUM_THREADS=4 PYTHONNOUSERSITE=1
export PATH=/root/fakeshield_envs/runtime312/bin:$PATH
out="${1:?fresh run name required}"
[[ "$out" =~ ^smoke_[a-zA-Z0-9_]+$ ]] || exit 2
mkdir "$out"
export FS_OUT="$PWD/$out"
cd FakeShield-main
export PYTHONPATH="$PWD/DTE-FDM"
python - <<'PY'
import ast,json,pathlib,os
t=ast.parse(pathlib.Path('playground/eval_jsonl.py').read_text())
q=next(x.value.value for x in ast.walk(t) if isinstance(x,ast.Assign) and getattr(x.targets[0],"id","")=="ps_text")
with open(os.path.join(os.environ['FS_OUT'],'questions.jsonl'),'w') as f:
 for p in sorted(pathlib.Path('playground/images').glob('*.jpg')): print(json.dumps(dict(image=str(p),text=q)),file=f)
PY
test "$(tail -1 ../verify_all.log)" = VERIFIED
nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | awk '$1<45000 {exit 1}'
python -u -m llava.eval.model_vqa --model-path ./weight/fakeshield-v1-22b/DTE-FDM --DTG-path ./weight/fakeshield-v1-22b/DTG.pth --question-file "$FS_OUT"/questions.jsonl --image-folder . --answers-file "$FS_OUT"/dte.jsonl
echo DTE_OK
export PYTHONPATH=$PWD/../smoke/loc
python -u ../smoke/loc/test.py --version ./weight/fakeshield-v1-22b/MFLM --DTE-FDM-output "$FS_OUT"/dte.jsonl --MFLM-output "$FS_OUT"/masks
echo MFLM_OK
