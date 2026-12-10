# 那个夏日已然饱和（简体中文歌词 MV 复刻渲染器）

基于 Python（Pillow + NumPy + FFmpeg）编写的竖排文字歌词 MV 渲染工具，致敬并复刻 **神绮一织（カンザキイオリ）** 原曲《あの夏が飽和する。》原版 MV 的极简纯白淡柠檬黄光晕与轻小说竖排动态美学。

> **重要提示**：出于版权保护，本仓库**不包含任何受版权保护的音频或成品视频文件**。请自行合法获取原曲音频（时长约 `06:25`）后在本地运行渲染。

## 画面预览

| 前奏 6 列竖排小说页 | 桥段唯一横排破格句 | 终章高潮多列包夹 |
| :---: | :---: | :---: |
| ![前奏预览](docs/preview_intro.jpg) | ![横排高潮预览](docs/preview_horizontal.jpg) | ![终章高潮预览](docs/preview_climax.jpg) |

## 特性

- **零外部图片依赖**：纯数学公式生成与原版一致的「纯白中心 → 淡柠檬黄椭圆光晕」底图，并还原开头 `00:00–00:16` 线性渐入与片尾长留白光晕。
- **中文出版级竖排与宽羽化渐变波**：支持右→左多列累积、竖排直角引号 `﹁﹂` 及右上角标点微调；复刻宽羽化水墨渐变波（Smooth Opacity Ramp）与浅雾态纯简体字符解码定格，拒绝生硬的打字机蹦字感。
- **零抖动 60fps 浮点亚像素拉远**：基于 `1.5×` 超采样列条带缓存 + 局部浮点亚像素仿射变换（Sub-pixel Affine Bicubic），缓速镜头拉远全程丝滑稳固，无 1px 阶梯颤动。
- **多核并行极速出片**：自动多进程分块渲染并直通 FFmpeg 管道编码（H.264 + AAC 192k + `faststart`），默认输出 `1920×1080 @ 60fps`。
- **高度可复用**：通过修改 [`lyrics_timeline.py`](lyrics_timeline.py) 里的 `PageSpec` 与 `ColumnSpec`，可轻松适配其他同风格竖排文字歌词 MV。

## 快速开始

### 1. 环境依赖

- Python 3.9+
- 系统已安装 `ffmpeg`（需包含 `libx264` 与 `aac` 编码器）

安装 Python 依赖：

```bash
pip install -r requirements.txt
```

### 2. 下载推荐字体

本项目默认使用免费开源可商用字体 **霞鹜文楷 GB Regular**（SIL OFL 1.1）：

1. 前往 [lxgw/LxgwWenkaiGB Releases](https://github.com/lxgw/LxgwWenkaiGB/releases) 下载 `LXGWWenKaiGB-Regular.ttf`；
2. 将字体放置于项目目录下：`./fonts/LXGWWenKaiGB-Regular.ttf`（或运行时通过 `--font` 指定任意本机字体）。

### 3. 准备音频文件（需自备）

请将你本地合法获取的原曲音频（约 `06:25` / `385s`）重命名为 `audio.mp3` 放在项目根目录，或运行时通过 `--audio` 参数指定路径。

### 4. 运行渲染

**仅渲染 12 张关键帧预览图（无需音频，2 秒完成）：**

```bash
python3 render_mv.py --preview
```

**渲染完整 1080p 60fps MV：**

```bash
python3 render_mv.py --audio ./audio.mp3 --fps 60 --workers 12
```

**常用命令行参数：**

| 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `--audio` | `./audio.mp3` | 原曲音频路径 |
| `--font` | `./fonts/LXGWWenKaiGB-Regular.ttf` | 渲染字体路径 |
| `--output` | `./那个夏日已然饱和_简体中文MV.mp4` | 输出 MP4 路径 |
| `--fps` | `60` | 输出帧率（可改为 `30` 以进一步加快渲染） |
| `--workers` | `CPU核心数 - 2` | 多进程并行渲染数 |
| `--preview` | 关闭 | 仅输出关键帧预览图到 `./preview_out/` |

## 许可证与版权声明

- **代码许可（MIT-0）**：本仓库原创的 Python 渲染与排版逻辑代码（[`render_mv.py`](render_mv.py) 及排版引擎结构）采用 [MIT No Attribution (MIT-0)](LICENSE) 协议开源，你可以自由修改、复用或用于其他歌词 MV 制作。
- **不适用 MIT-0 的内容**：
  1. **原曲与 MV 创意**：原曲《あの夏が飽和する。》（《那个夏日已然饱和》）的词曲、音频及原版 MV 视觉创意均归原作者 **神绮一织（カンザキイオリ）** 及相关版权方所有。
  2. **歌词中文翻译**：[`lyrics_timeline.py`](lyrics_timeline.py) 中的简体中文译词参考自网络公开流传的译本（原初译者暂未能考证）并结合日文原词做了节奏与意象微调，**该翻译文本不适用 MIT-0 协议**。如原译者看到并希望署名或调整，欢迎提 Issue 联系；使用者在二次分发或公开分享时，请自行遵守相关版权与署名规范，切勿用于商业盈利。
  3. **第三方字体**：推荐使用的霞鹜文楷 GB 遵循其自身的 SIL Open Font License 1.1 协议。
