"""
Chains: make_pairs -> finetune
Run after download_indian.py finishes.
"""
import subprocess, sys

def run(script):
    print(f"\n{'='*50}\nRunning {script}\n{'='*50}")
    r = subprocess.run([sys.executable, script], cwd="C:/Users/Tanvi/Desktop/matsya")
    if r.returncode != 0:
        print(f"[error] {script} failed (exit {r.returncode})")
        sys.exit(r.returncode)

run("dataset/make_pairs.py")
run("dataset/finetune.py")
print("\n[pipeline] All steps complete.")
