#!/usr/bin/env python3
"""
《那个夏日已然饱和》简体中文 MV 渲染器 (开源可移植版)
- 默认规格: 1920x1080 @ 60fps (可通过 --fps 调整)
- 视觉特性:
  * 纯数学公式生成「纯白中心 → 淡柠檬黄柔和椭圆光晕」底图，零外部图片依赖
  * 推荐搭配免费开源可商用字体「霞鹜文楷 GB Light (LXGWWenKaiGB-Light.ttf)」
  * 竖排右→左轻小说排版 + 04:15 横排破格大字 + 宽羽化水墨渐变波 + 浅雾态纯简体解码定格
  * 局部浮点亚像素仿射变换 (Sub-pixel Affine Bicubic)，缓速镜头拉远丝滑零抖动
"""

import argparse
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lyrics_timeline import ColumnSpec, PageSpec, build_pages

# =============================================================================
# 默认配置 (全部基于脚本所在目录，无硬编码绝对路径)
# =============================================================================
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_AUDIO = os.path.join(PROJECT_DIR, "audio.mp3")
DEFAULT_FONT = os.path.join(PROJECT_DIR, "fonts", "LXGWWenKaiGB-Regular.ttf")
DEFAULT_OUTPUT = os.path.join(PROJECT_DIR, "那个夏日已然饱和_简体中文MV.mp4")

WIDTH = 1920
HEIGHT = 1080
DURATION = 385.0

# 原版实测半透明中性灰墨色: 纯中性灰叠加在淡柠檬黄底图上，底色自然透入笔画
# (常规 46% 对应原版字芯 RGB≈156,156,144; 强调大字 56% 对应 RGB≈134,134,125)
INK_RGB = (40, 40, 38)
INK_MAX_ALPHA = {
    "normal": 0.46,
    "deep": 0.56,
    "soft": 0.38,
}

# 中文竖排标点映射与微调
VERT_MAP = {
    "「": "﹁",
    "」": "﹂",
    "『": "﹃",
    "』": "﹄",
}
VERT_TOPRIGHT_PUNCT = set("，。、")
NO_SCRAMBLE_CHARS = set("「」『』﹁﹂﹃﹄，。、？！…　 ")

# 纯简体中文诗意干扰字池 (仅在刚冒头的前 0.14s 浅雾态轻柔解码，绝无日文假名)
SCRAMBLE_POOL = (
    "夏雨光风声影梦记忆白昼蝉鸣时间笑颜世界逃亡旅途星夜清晨微光晴空云端"
    "告别温柔瞬间呼吸远方铁轨日记照片教室走廊季节余晖潮湿气息微热蓝天"
)

# 列条带超采样倍率 (保证浮点亚像素缩放后笔画依然极致锐利)
SUPERSAMPLE = 1.50


# =============================================================================
# 字体与纯数学背景光晕生成
# =============================================================================
@lru_cache(maxsize=64)
def get_font(font_path: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_path, px)


def build_base_background() -> np.ndarray:
    """
    纯数学公式生成与原版一致的 1920x1080 浮点 RGB 底图 (0..255):
    中心纯润象牙白 [255, 255, 246] → 四边淡柠檬黄 [253, 253, 180] → 四角 [253, 253, 146]
    """
    xs = np.linspace(-1.0, 1.0, WIDTH, dtype=np.float32)
    ys = np.linspace(-1.0, 1.0, HEIGHT, dtype=np.float32)
    xv, yv = np.meshgrid(xs, ys)
    r = np.sqrt(xv * xv + yv * yv)  # 0.0 (中心) ~ 1.414 (四角)

    # 使用平滑径向分段插值拟合原版淡柠檬黄光晕分布，零色带
    r_knots = np.array([0.0, 0.35, 0.65, 1.00, 1.42], dtype=np.float32)
    r_ch = np.interp(r, r_knots, [255.0, 255.0, 254.5, 253.5, 253.0])
    g_ch = np.interp(r, r_knots, [255.0, 254.5, 253.5, 253.0, 253.0])
    b_ch = np.interp(r, r_knots, [246.0, 240.0, 218.0, 180.0, 146.0])

    return np.stack([r_ch, g_ch, b_ch], axis=-1).astype(np.float32)


def get_background_image(t: float, bg_full: np.ndarray) -> Image.Image:
    """
    背景光晕时间曲线:
    - 0.0s ~ 16.0s: 从纯白 (255,255,255) 线性匀速染上淡柠檬黄光晕
    - 16.0s ~ 385.0s: 全程保持饱和淡柠檬黄光晕直到最后一帧
    """
    if t < 16.0:
        w = max(0.0, min(1.0, t / 16.0))
        arr = 255.0 * (1.0 - w) + bg_full * w
        return Image.fromarray(arr.astype(np.uint8), mode="RGB")
    return Image.fromarray(bg_full.astype(np.uint8), mode="RGB")


# =============================================================================
# 确定性字符跳动与列条带渲染
# =============================================================================
def pick_scramble_char(col_id: int, char_idx: int, step_idx: int) -> str:
    h = (col_id * 1315423911 + char_idx * 2654435761 + step_idx * 97531) & 0xFFFFFFFF
    return SCRAMBLE_POOL[h % len(SCRAMBLE_POOL)]


def render_column_strip(
    col: ColumnSpec,
    col_id: int,
    t: float,
    font_path: str,
    settled_cache: Dict[int, Tuple[Image.Image, float, float]],
) -> Tuple[Optional[Image.Image], float, float, bool]:
    text = col.text
    n = len(text)
    if n == 0 or t < col.t_start:
        return None, 0.0, 0.0, False

    # 双层动画全部完成条件: 整列统一淡入完成 且 最后一个字已蹦出定格
    char_pop_dur = 0.18
    scramble_dur = 0.12
    line_done_t = col.t_start + col.reveal_dur
    last_char_done_t = col.t_start + (n - 1) * col.char_step + max(char_pop_dur, scramble_dur)
    is_fully_settled = t >= max(line_done_t, last_char_done_t)
    if is_fully_settled and col_id in settled_cache:
        im, ax, ay = settled_cache[col_id]
        return im, ax, ay, True

    # 动画层 1: 整列统一平滑渐入透明度 (Layer Opacity)
    p_line = min(1.0, max(0.0, (t - col.t_start) / max(1e-4, col.reveal_dur)))
    line_alpha = p_line * p_line * (3.0 - 2.0 * p_line)
    if line_alpha <= 0.002:
        return None, 0.0, 0.0, False

    px = int(round(col.size * SUPERSAMPLE))
    font = get_font(font_path, px)
    rgb = INK_RGB
    max_alpha = INK_MAX_ALPHA.get(col.ink, INK_MAX_ALPHA["normal"])
    step = px * (1.0 + col.letter_spacing)
    pad = int(round(px * 0.65))
    wave_span = (n - 1) * col.char_step

    if col.orientation == "vertical":
        w = int(math.ceil(px * 1.6 + pad * 2))
        h = int(math.ceil(step * n + pad * 2))
        strip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(strip)
        cx = w / 2.0
        top_y = float(pad)

        any_vis = False
        for i, ch in enumerate(text):
            u = (i / (n - 1)) if n > 1 else 0.0
            t_ch = col.t_start + wave_span * (u ** 1.05) if col.char_step > 0 else col.t_start
            dt = t - t_ch
            if dt <= 0.0 or ch in (" ", "　"):
                continue

            any_vis = True
            # 动画层 2: 单字柔和蹦出 (0.18s) × 整列统一透明度 × 半透明灰墨上限
            char_alpha = 1.0 if col.char_step == 0 else min(1.0, dt / char_pop_dur)
            a_byte = int(round(line_alpha * char_alpha * max_alpha * 255))
            if a_byte <= 0:
                continue

            if col.scramble and col.char_step > 0 and ch not in NO_SCRAMBLE_CHARS and dt < scramble_dur:
                step_idx = int(dt / 0.055)
                disp_ch = pick_scramble_char(col_id, i, step_idx)
            else:
                disp_ch = VERT_MAP.get(ch, ch)

            cy = top_y + i * step + px * 0.5
            ox, oy = 0.0, 0.0
            if disp_ch in VERT_TOPRIGHT_PUNCT:
                ox = px * 0.34
                oy = -px * 0.32
            elif disp_ch == "﹁":
                oy = px * 0.16
            elif disp_ch == "﹂":
                oy = -px * 0.14

            bbox = draw.textbbox((0, 0), disp_ch, font=font)
            bw = bbox[2] - bbox[0]
            bh = bbox[3] - bbox[1]
            tx = cx - bw / 2.0 - bbox[0] + ox
            ty = cy - bh / 2.0 - bbox[1] + oy
            draw.text((tx, ty), disp_ch, font=font, fill=(rgb[0], rgb[1], rgb[2], a_byte))

        if not any_vis:
            return None, 0.0, 0.0, False

        if is_fully_settled:
            settled_cache[col_id] = (strip, cx, top_y)
        return strip, cx, top_y, True

    else:
        w = int(math.ceil(step * n + pad * 2))
        h = int(math.ceil(px * 1.8 + pad * 2))
        strip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(strip)
        cy = h / 2.0
        left_x = (w - step * (n - 1)) / 2.0

        any_vis = False
        for i, ch in enumerate(text):
            u = (i / (n - 1)) if n > 1 else 0.0
            t_ch = col.t_start + wave_span * (u ** 1.05) if col.char_step > 0 else col.t_start
            dt = t - t_ch
            if dt <= 0.0 or ch in (" ", "　"):
                continue

            any_vis = True
            char_alpha = 1.0 if col.char_step == 0 else min(1.0, dt / char_pop_dur)
            a_byte = int(round(line_alpha * char_alpha * max_alpha * 255))
            if a_byte <= 0:
                continue

            if col.scramble and col.char_step > 0 and ch not in NO_SCRAMBLE_CHARS and dt < scramble_dur:
                step_idx = int(dt / 0.055)
                disp_ch = pick_scramble_char(col_id, i, step_idx)
            else:
                disp_ch = ch

            cx_ch = left_x + i * step
            bbox = draw.textbbox((0, 0), disp_ch, font=font)
            bw = bbox[2] - bbox[0]
            bh = bbox[3] - bbox[1]
            tx = cx_ch - bw / 2.0 - bbox[0]
            ty = cy - bh / 2.0 - bbox[1]
            draw.text((tx, ty), disp_ch, font=font, fill=(rgb[0], rgb[1], rgb[2], a_byte))

        if not any_vis:
            return None, 0.0, 0.0, False

        if is_fully_settled:
            settled_cache[col_id] = (strip, w / 2.0, cy)
        return strip, w / 2.0, cy, True


# =============================================================================
# 单帧合成器
# =============================================================================
class MVRenderer:
    def __init__(self, font_path: str):
        self.font_path = font_path
        self.pages: List[PageSpec] = build_pages()
        self.bg_full: np.ndarray = build_base_background()
        self.col_ids: Dict[Tuple[int, int], int] = {}
        cid = 1
        for pi, page in enumerate(self.pages):
            for ci in range(len(page.columns)):
                self.col_ids[(pi, ci)] = cid
                cid += 1
        self.settled_cache: Dict[int, Tuple[Image.Image, float, float]] = {}

    def render_frame(self, t: float) -> Image.Image:
        canvas = get_background_image(t, self.bg_full)
        cx_scr = WIDTH / 2.0
        cy_scr = HEIGHT / 2.0

        active_pages = [
            (pi, p) for pi, p in enumerate(self.pages)
            if p.t_start <= t <= p.t_end
        ]
        if not active_pages:
            return canvas

        canvas_rgba = canvas.convert("RGBA")

        for pi, page in active_pages:
            rem = page.t_end - t
            if rem < page.fade_out:
                pf = max(0.0, rem / max(1e-4, page.fade_out))
                page_alpha = pf if page.linear_fade else (pf * pf * (3.0 - 2.0 * pf))
            else:
                page_alpha = 1.0

            if page_alpha <= 0.002:
                continue

            for ci, col in enumerate(page.columns):
                if t < col.t_start:
                    continue
                cid = self.col_ids[(pi, ci)]
                strip, ax, ay, vis = render_column_strip(
                    col, cid, t, self.font_path, self.settled_cache
                )
                if not vis or strip is None:
                    continue

                dt_col = max(0.0, t - col.t_start)
                rel_scale = math.exp(-page.zoom_rate * dt_col)
                scale_factor = rel_scale / SUPERSAMPLE

                birth_x = col.x_norm * WIDTH
                birth_y = col.y_norm * HEIGHT
                cur_x = cx_scr + (birth_x - cx_scr) * rel_scale
                cur_y = cy_scr + (birth_y - cy_scr) * rel_scale

                fx0 = cur_x - ax * scale_factor
                fy0 = cur_y - ay * scale_factor
                fx1 = fx0 + strip.width * scale_factor
                fy1 = fy0 + strip.height * scale_factor

                x0 = max(0, int(math.floor(fx0)) - 4)
                y0 = max(0, int(math.floor(fy0)) - 4)
                x1 = min(WIDTH, int(math.ceil(fx1)) + 4)
                y1 = min(HEIGHT, int(math.ceil(fy1)) + 4)
                out_w = x1 - x0
                out_h = y1 - y0
                if out_w <= 0 or out_h <= 0:
                    continue

                inv_s = 1.0 / scale_factor
                affine_mat = (
                    inv_s, 0.0, (x0 - cur_x) * inv_s + ax,
                    0.0, inv_s, (y0 - cur_y) * inv_s + ay,
                )
                scaled = strip.transform(
                    (out_w, out_h),
                    Image.Transform.AFFINE,
                    affine_mat,
                    resample=Image.Resampling.BICUBIC,
                )

                if page_alpha < 0.998:
                    r, g, b, a = scaled.split()
                    a = a.point(lambda v: int(v * page_alpha))
                    scaled = Image.merge("RGBA", (r, g, b, a))

                canvas_rgba.alpha_composite(scaled, dest=(x0, y0))

        return canvas_rgba.convert("RGB")


# =============================================================================
# 多进程分段渲染 + FFmpeg 管道编码
# =============================================================================
def render_chunk(args: Tuple[int, int, int, int, str, str]) -> str:
    chunk_idx, start_frame, end_frame, fps, font_path, out_path = args
    renderer = MVRenderer(font_path=font_path)

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f in range(start_frame, end_frame):
            t = f / fps
            img = renderer.render_frame(t)
            proc.stdin.write(img.tobytes())
            if f % 600 == 0 and len(renderer.settled_cache) > 40:
                renderer.settled_cache.clear()
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg chunk {chunk_idx} failed with code {ret}")
    return out_path


def run_preview(font_path: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    renderer = MVRenderer(font_path=font_path)

    sample_times = [
        ("01_intro_022s", 22.0),
        ("02_title_046s", 46.0),
        ("03_v1a_075s", 75.5),
        ("04_pre1_099s", 99.5),
        ("05_ch1_124s", 124.8),
        ("06_ch1b_130s", 130.0),
        ("07_ch2_214s", 214.0),
        ("08_br_horiz_258s", 258.2),
        ("09_bkdn_270s", 270.0),
        ("10_fin_a_303s", 303.0),
        ("11_fin_b_321s", 321.8),
        ("12_outro_353s", 353.0),
    ]
    for name, t in sample_times:
        im = renderer.render_frame(t)
        p = os.path.join(out_dir, f"{name}.png")
        im.save(p)
        print(f"Saved preview: {p}")


def run_full_render(audio_path: str, font_path: str, output_mp4: str, fps: int, workers: int):
    if not os.path.isfile(audio_path):
        print(
            f"[错误] 未找到音频文件: {audio_path}\n"
            "因版权原因，本仓库不包含音频文件。请自备原曲音频（时长约 06:25）并放置为 ./audio.mp3，"
            "或通过 --audio /path/to/song.mp3 指定路径。",
            file=sys.stderr,
        )
        sys.exit(1)

    t0 = time.time()
    total_frames = int(round(DURATION * fps))
    tmp_dir = os.path.join(PROJECT_DIR, "tmp_chunks")
    os.makedirs(tmp_dir, exist_ok=True)

    frames_per_worker = (total_frames + workers - 1) // workers
    tasks = []
    for i in range(workers):
        sf = i * frames_per_worker
        ef = min(total_frames, (i + 1) * frames_per_worker)
        if sf >= ef:
            break
        chunk_path = os.path.join(tmp_dir, f"chunk_{i:02d}.mp4")
        tasks.append((i, sf, ef, fps, font_path, chunk_path))

    print(f"Starting full 1080p @ {fps}fps render: {total_frames} frames across {len(tasks)} workers...")
    with ProcessPoolExecutor(max_workers=len(tasks)) as ex:
        chunk_paths = list(ex.map(render_chunk, tasks))

    render_elapsed = time.time() - t0
    print(f"All chunks rendered in {render_elapsed:.1f}s. Concatenating and muxing audio...")

    concat_list = os.path.join(tmp_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for p in chunk_paths:
            f.write(f"file '{p}'\n")

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", concat_list,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        output_mp4,
    ]
    subprocess.check_call(cmd)

    for p in chunk_paths:
        if os.path.exists(p):
            os.remove(p)
    if os.path.exists(concat_list):
        os.remove(concat_list)
    try:
        os.rmdir(tmp_dir)
    except OSError:
        pass

    total_elapsed = time.time() - t0
    size_mb = os.path.getsize(output_mp4) / (1024 * 1024)
    print(f"Done! Output: {output_mp4} ({size_mb:.2f} MB) in {total_elapsed:.1f}s.")


def main():
    parser = argparse.ArgumentParser(description="《那个夏日已然饱和》简体中文 MV 渲染器")
    parser.add_argument("--audio", default=DEFAULT_AUDIO, help="音频文件路径 (默认 ./audio.mp3)")
    parser.add_argument("--font", default=DEFAULT_FONT, help="字体文件路径 (默认 ./fonts/LXGWWenKaiGB-Light.ttf)")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="输出 MP4 路径")
    parser.add_argument("--fps", type=int, default=60, help="输出帧率 (默认 60)")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 2), help="并行渲染进程数")
    parser.add_argument("--preview", action="store_true", help="仅渲染关键帧预览图到 ./preview_out/")
    args = parser.parse_args()

    if not os.path.isfile(args.font):
        print(
            f"[错误] 未找到字体文件: {args.font}\n"
            "请下载免费开源字体「霞鹜文楷 GB Regular」并放置于 ./fonts/LXGWWenKaiGB-Regular.ttf，"
            "或通过 --font 指定本机字体路径。\n"
            "下载地址: https://github.com/lxgw/LxgwWenkaiGB/releases",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.preview:
        run_preview(args.font, os.path.join(PROJECT_DIR, "preview_out"))
    else:
        run_full_render(args.audio, args.font, args.output, args.fps, args.workers)


if __name__ == "__main__":
    main()
