"""Curve 2: two experiments in parallel, one per T4 (CUDA_VISIBLE_DEVICES), each = curve1/train.py with other settings.
A: Vietnamese labels 'Câu hỏi/Trả lời'. B: LR 5e-4. Baseline = curve-1 (English labels, LR 2e-4)."""
import glob, os, subprocess, sys
subprocess.run("pip install -q unsloth 2>&1 | tail -3", shell=True)
import shutil
shutil.copy(glob.glob("/kaggle/input/**/curve_train.py", recursive=True)[0], "/kaggle/working/curve_train.py")
procs = []
for gpu, name, extra in [("0", "A_vi_labels", {"LABEL_Q": "Câu hỏi", "LABEL_A": "Trả lời"}), ("1", "B_lr5e-4", {"LR": "5e-4"})]:
    out = f"/kaggle/working/{name}"
    os.makedirs(out, exist_ok=True)
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": gpu, "OUT_DIR": out, "SKIP_PIP": "1", **extra}
    log = open(f"/kaggle/working/{name}.log", "w")
    procs.append(subprocess.Popen([sys.executable, "-u", "/kaggle/working/curve_train.py"], env=env, cwd=out, stdout=log, stderr=subprocess.STDOUT))
print("started", [p.pid for p in procs], flush=True)
for p in procs:
    p.wait()
for n in ("A_vi_labels", "B_lr5e-4"):
    print(open(f"/kaggle/working/{n}.log").read()[-3000:])
