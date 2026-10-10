"""等 RealVisXL V5.0 下载完，自动用它再出一套"航拍照片风森林"（2026-10-10）。

为什么要有这个：今天外网被限速到 ~1 MB/s，6.9 GB 的底模要下一个多小时；
与其人工盯着，不如挂个计划任务——下载任务一结束，它就自动出图（产物单独放一个目录，方便对比）。

判断"下完"的方式：文件大小连续 3 次（间隔 60s）不再增长，且 ≥ 6.5 GB。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CKPT = Path(r"E:\ComfyUI\ComfyUI-aki-v1.5\ComfyUI-aki-v1.5\models\checkpoints\RealVisXL_V5.0_fp16.safetensors")
MIN_BYTES = int(6.5 * 1024 ** 3)
OUT = ROOT / "outputs" / "forest_aerial_realvis"


def main() -> int:
    print(f"[wait] 等 {CKPT.name} 下完（≥6.5GB，且 3 分钟不再变大）…", flush=True)
    last = -1
    stable = 0
    for _ in range(400):                      # 最多等 ~6.7 小时
        size = CKPT.stat().st_size if CKPT.exists() else 0
        if size >= MIN_BYTES and size == last:
            stable += 1
        else:
            stable = 0
        last = size
        print(f"[wait] {size / 1024**3:.2f} GB（稳定 {stable}/3）", flush=True)
        if stable >= 3:
            break
        time.sleep(60)
    else:
        print("[wait] 等太久了，放弃", flush=True)
        return 1
    print("[gen] 底模就绪，开始出图", flush=True)
    rc = subprocess.call([sys.executable, str(ROOT / "tools" / "gen_forest_aerial.py"),
                          CKPT.name, "0", str(OUT), "1024"], cwd=str(ROOT))
    print(f"[gen] 结束，返回码 {rc}；产物在 {OUT}", flush=True)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
