import os
import subprocess
import sys

# 项目根目录 = 当前工作目录（必须在 D:\LSB-Lab-C 下运行）
ROOT = os.path.abspath(".")
PY = sys.executable

def find_script(name):
    """在常见位置查找脚本，返回相对路径或 None"""
    candidates = [
        name,
        os.path.join("tools", name),
        os.path.join("experiments", name),
        os.path.join("experiments", "noise", name),
        os.path.join("experiments", "crop", name),
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(ROOT, c)):
            return c
    return None

def run(script_name, required=True):
    script = find_script(script_name)
    if script is None:
        msg = f"[SKIP] 找不到脚本：{script_name}"
        print(msg)
        if required:
            raise FileNotFoundError(msg)
        return
    print(f">>> {PY} {script}")
    subprocess.check_call([PY, script], cwd=ROOT)

def main():
    # 1) 生成测试图（必需）
    run("make_test_images.py", required=True)

    # 2) 生成载密图（必需）
    run("make_stego.py", required=True)

    # 3) E1 噪声实验（必需）
    run("add_noise.py", required=True)

    # 4) E3 剪裁实验（必需）
    run("run_crop.py", required=True)

    print("ALL DONE: 测试图 -> 载密图 -> E1 噪声 -> E3 剪裁 已全部完成")
    print("产物目录：", os.path.join(ROOT, "images", "output"))

if __name__ == "__main__":
    main()