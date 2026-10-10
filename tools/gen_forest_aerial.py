"""航拍照片风：夕阳下的绿色森林（斜向下俯视，光从右边来）——2026-10-10 用户需求。

用户三次修正后的最终要求：
  1. **照片风**（不是插画/动漫）→ 用写实底模（RealVisXL V5.0），提示词写成摄影散文；
  2. **航拍风格的高空斜向下俯视**（不是地面平视、也不是纯垂直俯拍）；
  3. **绿色为主、只带一点橙**（之前整张都橙了）。

用法：
    python tools\\gen_forest_aerial.py [底模] [每张几版=1] [输出目录] [宽度=1024]

产物：<输出目录>/<名字>_<版号>.png（默认 outputs\\forest_aerial\\），已存在会跳过、可重复跑。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.comfy_client import ComfyClient  # noqa: E402

DEFAULT_CKPT = "RealVisXL_V5.0_fp16.safetensors"

# 照片风负向：把插画/动漫/3D 全赶走，并压掉"整张发橙"的倾向
NEG = (
    # 画风
    "illustration, anime, cartoon, manga, painting, drawing, sketch, digital art, 3d render, cgi, "
    "flat color, cel shading, concept art, unreal engine, video game, "
    # 色调：不要整张橙
    "orange filter, sepia, monochrome orange, fully orange leaves, autumn only, oversaturated, "
    "hdr, heavy vignette, "
    # 视角：不要地面平视
    "ground level, eye level, from below, worm's eye view, standing on the ground, "
    "close-up of leaves, shallow depth of field portrait, "
    # 其它
    "people, person, human, buildings, house, city, car, text, watermark, signature, logo, "
    "worst quality, low quality, lowres, blurry, jpeg artifacts, deformed"
)

# 摄影散文式正向（写实模型比 tag 串更吃这种写法）
BASE = (
    "aerial drone photograph taken from high altitude, oblique downward view about 45 degrees, "
    "vast dense green forest, lush green tree canopy, deep green foliage, only a few warm orange highlights, "
    "golden hour sunset light coming from the right side, warm rim light on the right edges of the trees, "
    "long shadows stretching to the left, atmospheric haze in the distance, "
    "photorealistic, professional landscape photography, 35mm, sharp details, natural colors, "
    "high dynamic range, realistic textures, "
)

# (名字, 该张独有的场景描述, 张数)
JOBS = [
    ("ph_canopy", "looking almost straight down at the dense green treetops, endless forest canopy, "
                  "a small river glinting far below", 2),
    ("ph_valley", "a green forested valley with a winding river seen from high above, "
                  "mist between the hills, distant blue mountains", 2),
    ("ph_mountain", "green forested mountain slopes, layered ridges receding into haze, "
                    "pine trees and broadleaf trees mixed", 1),
    ("ph_lake", "a calm forest lake surrounded by green trees seen from high altitude, "
                "sunlight reflecting on the water from the right", 1),
    ("ph_mist", "early evening mist drifting between green trees seen from above, "
                "warm light shafts entering from the right side", 1),
    ("ph_road", "a narrow road cutting through an immense green forest far below, "
                "tiny scale, long shadows to the left", 1),
]


def main() -> int:
    args = sys.argv[1:]
    ckpt = args[0] if args else DEFAULT_CKPT
    extra_variants = int(args[1]) if len(args) > 1 else 0
    out_dir = Path(args[2]).resolve() if len(args) > 2 else ROOT / "outputs" / "forest_aerial"
    width = int(args[3]) if len(args) > 3 else 1024
    out_dir.mkdir(parents=True, exist_ok=True)
    client = ComfyClient("http://127.0.0.1:8188")
    ok, info = client.ping()
    if not ok:
        print("连不上 ComfyUI：", info)
        return 1
    try:
        have = client.checkpoints()
    except Exception as exc:                                  # noqa: BLE001
        print("取底模列表失败：", exc)
        return 1
    if ckpt not in have:
        print(f"底模 {ckpt} 不在 ComfyUI 列表里。可用的有：")
        for n in have:
            print("   ", n)
        return 1
    total = sum(j[2] for j in JOBS) + extra_variants
    print(f"底模 {ckpt}｜方形 {width}×{width}｜共 {total} 张｜输出 {out_dir}")
    n = 0
    for name, scene, count in JOBS:
        job_count = max(1, count + extra_variants)
        for v in range(job_count):
            n += 1
            seed = 20261011 + abs(hash(name)) % 9973 + v * 211
            dst = out_dir / f"{name}_{v + 1:02d}.png"
            if dst.exists() and dst.stat().st_size > 0:
                print(f"  [{n}/{total}] 跳过（已存在）{dst.name}")
                continue
            wf = ComfyClient.workflow(ckpt, BASE + scene, NEG, width, width,
                                      steps=40, cfg=5.0, seed=seed,
                                      sampler="dpmpp_2m", scheduler="karras")
            t0 = time.time()
            try:
                files = client.wait(client.submit(wf), out_dir, dst.stem, timeout=900)
            except Exception as exc:                          # noqa: BLE001
                print(f"  [{n}/{total}] {dst.name} 失败：{exc}")
                continue
            if files:
                if files[0] != dst:
                    files[0].replace(dst)
                print(f"  [{n}/{total}] {dst.name} 完成 {time.time() - t0:.0f}s")
            else:
                print(f"  [{n}/{total}] {dst.name} 没出图")
    print("全部完成 →", out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
