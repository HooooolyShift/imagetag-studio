"""生成"工业电力风格日式鸟居（鸟居当输电塔用）"的三视图参考图。

用法：
    python tools\\gen_torii_views.py [底模] [每种风格几张=2] [宽度=1216] [输出目录]

产物：<输出目录>/<风格>_<版号>.png（默认 outputs\\torii_views\\）
已存在的会跳过，可反复跑（断电/中断后接着出）。

提示词思路（2026-10-09 用户需求）：
  · 三视图 = `reference sheet, multiple views, front view, side view, from above, orthographic`；
  · 工业电力 = `transmission tower, power lines, utility pole, steel, lattice, industrial, electricity`；
  · 日式鸟居 = `torii, shrine`；线稿/蓝图 = `blueprint, linechart? → lineart, schematic, diagram, monochrome`。
  实测词表里**没有** technical drawing / insulator / exploded view，所以用 schematic/diagram/utility pole 代替。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.comfy_client import ComfyClient  # noqa: E402

DEFAULT_CKPT = "WAI-illustrious-SDXL-v17.safetensors"
ASPECT = 1216 / 832

NEG = (
    "lowres, worst quality, low quality, bad anatomy, bad hands, extra digits, deformed, "
    "watermark, signature, username, artist name, text, logo, jpeg artifacts, cropped, out of frame, "
    "1girl, 1boy, person, people, crowd, realistic, photorealistic, 3d, cgi"
)

# 第二轮（2026-10-09 下午）教训：把 "shrine gate" 留在正向会把模型带向**神社建筑群**（神殿/红塔），
# 所以：① 只留 torii 并加权；② 明确"两根钢柱 + 顶部横梁 + 钢桁架 + 电线"的结构词；
# ③ 负向把建筑类词全赶走（shrine/temple/pagoda/roof/building…）。
COMMON = (
    "(torii:1.35), two tall steel pillars, top horizontal beam, steel frame, truss, lattice, "
    "cross bracing, rivets, girders, transmission tower, power lines, cables, utility pole, "
    "electricity, industrial, metal, weathered steel, "
    "reference sheet, multiple views, front view, side view, from above, orthographic, "
    "concept art, detailed, masterpiece, best quality, very aesthetic, absurdres"
)

NO_BUILDING = ("shrine, temple, pagoda, building, house, roof, stairs, wall, castle, "
               "village, town, lantern, torii gate building")

# (风格名, 正向提示词, 额外负向)
JOBS = [
    ("v2_blueprint_3view",
     "blueprint, monochrome, white lines on blue background, lineart, schematic, diagram, "
     "orthographic projection, grid paper, measurements, three views layout, "
     + COMMON,
     "colorful, painting, shading, background scenery, " + NO_BUILDING),
    ("v2_lineart_3view",
     "lineart, monochrome, greyscale, white background, clean thin lines, technical illustration, "
     "schematic, diagram, front view, side view, from above, three views, "
     + COMMON,
     "colorful, painting, blue background, " + NO_BUILDING),
    ("v2_render_sunset",
     "full color, cel shading, vermilion painted steel, rusted metal, sunset sky, glowing power lines, "
     "power line field, many transmission towers in the background, dramatic lighting, "
     + COMMON,
     "monochrome, greyscale, " + NO_BUILDING),
    ("v2_render_day",
     "full color, cel shading, red painted steel torii gate shaped like a transmission tower, "
     "ceramic insulators on the crossbeam, sagging high voltage cables, blue sky, clouds, "
     "rice field below, clean composition, "
     + COMMON,
     "monochrome, greyscale, " + NO_BUILDING),
    ("v2_blueprint_isometric",
     "blueprint, monochrome, white lines on blue background, isometric view, three quarter view, "
     "plus front view and side view, callouts, annotated, concept sheet, "
     + COMMON,
     "colorful, painting, " + NO_BUILDING),
    # ── v3：套 HF 上的 SDXL 蓝图 LoRA（blueprints_style_SDXL.safetensors）后的"工程三视图"版 ──
    ("v3_lora_orthographic",
     "orthographic projection, front view, side view, top view, from above, same scale, aligned views, "
     "white background, lineart, measurement lines, dimensions, blueprint grid, engineering sheet, "
     + COMMON,
     "colorful, painting, perspective, " + NO_BUILDING),
    ("v3_lora_blueprint",
     "blueprint, monochrome, cyan background, white lines, grid paper, callouts, annotated, "
     "front view, side view, top view, cross section, detail views, "
     + COMMON,
     "colorful, painting, " + NO_BUILDING),
    ("v3_lora_colored",
     "full color, red painted steel, industrial concept art, sunset, power line field, "
     "front view, side view, from above, three views sheet, "
     + COMMON,
     "monochrome, " + NO_BUILDING),
]


def main() -> int:
    args = sys.argv[1:]
    ckpt = args[0] if args else DEFAULT_CKPT
    variants = int(args[1]) if len(args) > 1 else 2
    width = int(args[2]) if len(args) > 2 else 1216
    height = int(round(width / ASPECT / 8)) * 8
    out_dir = Path(args[3]).resolve() if len(args) > 3 else ROOT / "outputs" / "torii_views"
    lora = args[4] if len(args) > 4 else ""
    lora_strength = float(args[5]) if len(args) > 5 else 0.8
    out_dir.mkdir(parents=True, exist_ok=True)
    client = ComfyClient("http://127.0.0.1:8188")
    ok, info = client.ping()
    if not ok:
        print("连不上 ComfyUI：", info)
        return 1
    print(f"底模 {ckpt}｜尺寸 {width}×{height}｜每种风格 {variants} 张｜输出 {out_dir}")
    for name, prompt, neg_extra in JOBS:
        for v in range(variants):
            seed = 20261009 + abs(hash(name)) % 9973 + v * 131
            dst = out_dir / f"{name}_{v + 1:02d}.png"
            if dst.exists() and dst.stat().st_size > 0:
                print(f"  跳过（已存在）：{dst.name}")
                continue
            wf = ComfyClient.workflow(ckpt, prompt, f"{NEG}, {neg_extra}", width, height,
                                      steps=60, cfg=5.5, seed=seed,
                                      sampler="dpmpp_2m", scheduler="karras")
            if lora:
                # 在 checkpoint 和采样器之间插一个 LoraLoader（ComfyUI 也认 diffusers 格式的 LoRA）
                wf["10"] = {"class_type": "LoraLoader", "inputs": {
                    "lora_name": lora, "strength_model": lora_strength,
                    "strength_clip": lora_strength, "model": ["4", 0], "clip": ["4", 1]}}
                wf["3"]["inputs"]["model"] = ["10", 0]
                wf["6"]["inputs"]["clip"] = ["10", 1]
                wf["7"]["inputs"]["clip"] = ["10", 1]
            t0 = time.time()
            try:
                pid = client.submit(wf)
                files = client.wait(pid, out_dir, dst.stem, timeout=900)
            except Exception as exc:                          # noqa: BLE001
                print(f"  {dst.name} 失败：{exc}")
                continue
            if files:
                # wait() 会写成 <stem>.png / <stem>_1.png，统一改成 dst
                if files[0] != dst:
                    files[0].replace(dst)
                print(f"  {dst.name} 完成 {time.time() - t0:.0f}s")
            else:
                print(f"  {dst.name} 没出图")
    print("全部完成 →", out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
