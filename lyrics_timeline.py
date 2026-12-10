"""
《那个夏日已然饱和》简体中文 MV 歌词时间轴与镜头编排 (Master — 原版工程级复刻)
- 严格对齐网易云 LRC 起唱时间 + 原版 MV 像素级曲线测量 (开头 0-16s 线性光晕、片尾不回白、18s/20s 漫长线性渐隐)
- 精修简体中文译词：忠实于神崎伊织日文原词，修正误译并优化轻小说韵律与拍点
- 宽羽化水墨渐变波 + 浅雾态纯简体 scramble 定格 + 逐小句起止精确对拍
- 100% 纯简体中文，无任何日文字符
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ColumnSpec:
    text: str
    t_start: float              # 该列开始浮现的时间 (秒)
    x_norm: float               # 出场时刻屏幕 X 归一化位置 (0.0 左 ~ 1.0 右)
    y_norm: float               # 出场时刻屏幕顶部 Y 归一化位置 (横排时为中心 Y)
    size: int = 44              # 出场时刻在 1920x1080 下的字号 (px)
    dur: Optional[float] = None # 该小句从起唱到唱完的总时长 (秒); None 表示整列同步淡入
    char_step: float = 0.0      # 自动由 dur 反算
    reveal_dur: float = 0.24    # 单字淡入波宽 (秒)
    ink: str = "normal"         # "normal" | "deep" | "soft"
    orientation: str = "vertical"  # "vertical" | "horizontal"
    letter_spacing: float = 0.12   # 字距倍率
    scramble: bool = True       # 新字浅雾态纯简体字符解码定格

    def __post_init__(self):
        if self.dur is not None:
            # 复刻原版 AE 双层叠加机制：
            # 1) line_fade_dur (存放在 reveal_dur): 整列统一从 0% 平滑加深至 100% 的时长
            #    (若外部显式传入非默认 reveal_dur，如横排重击大字的 0.20s，则尊重显式设定)
            if self.reveal_dur == 0.24:
                self.reveal_dur = min(1.75, max(0.85, self.dur * 0.72))
            n = len(self.text)
            if n > 1:
                span = max(0.25, self.dur - 0.12)
                self.char_step = span / (n - 1)
            else:
                self.char_step = 0.0
        else:
            self.char_step = 0.0


@dataclass
class PageSpec:
    name: str
    t_start: float              # 页面开始时间
    t_end: float                # 页面完全消失时间
    zoom_rate: float = 0.016    # 每秒自然指数拉远速率
    fade_out: float = 0.55      # 页面末尾整体淡出时长 (秒)
    linear_fade: bool = False   # True 时使用原版尾句/片尾的极缓线性渐隐曲线
    columns: List[ColumnSpec] = field(default_factory=list)


def build_pages() -> List[PageSpec]:
    pages: List[PageSpec] = []

    # =========================================================================
    # Page 1: Intro (00:15.0 – 00:39.8) — 实测原版: 15s~18s 3秒淡入, 37s~39.8s 2.8秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="intro",
        t_start=15.0,
        t_end=39.8,
        zoom_rate=0.010,
        fade_out=2.8,
        columns=[
            ColumnSpec("「昨天我杀了人」", 15.0, 0.660, 0.130, size=34, dur=None, reveal_dur=3.0, scramble=False),
            ColumnSpec("你这样说道。", 15.0, 0.596, 0.150, size=34, dur=None, reveal_dur=3.0, scramble=False),
            ColumnSpec("在梅雨里淋得浑身湿透，站在房门前哭泣。", 15.0, 0.532, 0.150, size=34, dur=None, reveal_dur=3.0, scramble=False),
            ColumnSpec("明明夏天才刚刚开始，", 15.0, 0.468, 0.150, size=34, dur=None, reveal_dur=3.0, scramble=False),
            ColumnSpec("你却止不住地颤抖。", 15.0, 0.404, 0.150, size=34, dur=None, reveal_dur=3.0, scramble=False),
            ColumnSpec("由这样的故事拉开的，那个夏日的记忆。", 15.0, 0.340, 0.150, size=34, dur=None, reveal_dur=3.0, scramble=False),
        ],
    ))

    # =========================================================================
    # Page 2: Title Card (00:40.0 – 00:55.0) — 实测原版: 40s~42.5s 淡入, 52s~55s 3.0秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="title",
        t_start=40.0,
        t_end=55.0,
        zoom_rate=0.008,
        fade_out=3.0,
        columns=[
            ColumnSpec("那个夏日已然饱和。", 40.0, 0.500, 0.315, size=40, dur=None, reveal_dur=2.5, scramble=False),
        ],
    ))

    # =========================================================================
    # Page 3: Verse 1A (00:56.1 – 01:16.7)
    # =========================================================================
    pages.append(PageSpec(
        name="verse1a",
        t_start=56.1,
        t_end=76.7,
        zoom_rate=0.022,
        fade_out=0.55,
        columns=[
            ColumnSpec("「杀掉的是邻座的、总是欺负我的那家伙。", 56.25, 0.805, 0.105, size=40, dur=4.35),
            ColumnSpec("已经受够了，推了他的肩膀一下，", 61.00, 0.685, 0.145, size=40, dur=2.50),
            ColumnSpec("结果撞到了不太妙的地方。", 63.80, 0.575, 0.165, size=42, dur=2.25),
            ColumnSpec("反正这里也没法再待下去了，", 66.45, 0.465, 0.215, size=40, dur=2.35),
            ColumnSpec("干脆去个遥远的地方死掉算了。」", 69.05, 0.360, 0.165, size=40, dur=2.30),
            ColumnSpec("面对你，我这样说道：", 71.65, 0.260, 0.155, size=42, dur=1.95),
            ColumnSpec("「那把我也一起带走吧。」", 73.95, 0.170, 0.220, size=50, dur=2.25, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 4: Pre-Chorus 1 (01:16.8 – 01:43.75) — 实测原版: 102.5s~103.75s 1.25秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="prechorus1",
        t_start=76.8,
        t_end=103.75,
        zoom_rate=0.021,
        fade_out=1.25,
        columns=[
            ColumnSpec("带上钱包，带上小刀，", 76.95, 0.720, 0.145, size=48, dur=2.35),
            ColumnSpec("掌机和游戏也一并塞进包里，", 79.65, 0.275, 0.145, size=46, dur=2.45),
            ColumnSpec("不需要的东西就全部毁掉吧，", 82.45, 0.500, 0.125, size=50, dur=3.50),
            ColumnSpec("那张照片也是，", 87.65, 0.610, 0.160, size=44, dur=1.20),
            ColumnSpec("那本日记也是，", 89.05, 0.390, 0.315, size=44, dur=1.10),
            ColumnSpec("事到如今都已经不需要了。", 90.30, 0.205, 0.215, size=46, dur=2.35),
            ColumnSpec("杀人犯与废物的", 93.00, 0.805, 0.145, size=52, dur=3.10, ink="deep"),
            ColumnSpec("你与我的旅行。", 96.80, 0.145, 0.235, size=60, dur=2.60, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 5: Chorus 1A (01:43.3 – 02:05.35)
    # =========================================================================
    pages.append(PageSpec(
        name="chorus1a",
        t_start=103.3,
        t_end=126.10,
        zoom_rate=0.028,
        fade_out=1.15,
        columns=[
            ColumnSpec("于是我们逃了出来。", 103.40, 0.500, 0.110, size=62, dur=2.30, ink="deep"),
            ColumnSpec("从这狭小无比的世界里。", 106.00, 0.725, 0.135, size=52, dur=2.65),
            ColumnSpec("家人也好，班里的家伙们也好，", 109.00, 0.350, 0.135, size=50, dur=2.35),
            ColumnSpec("全部抛弃，只剩你我二人，", 111.65, 0.235, 0.165, size=50, dur=2.45),
            ColumnSpec("去往遥远空无一人的地方一起死去吧。", 114.40, 0.805, 0.085, size=46, dur=3.95),
            ColumnSpec("这个世界早就毫无价值了。", 118.80, 0.145, 0.095, size=62, dur=2.40, ink="deep"),
            ColumnSpec("杀人犯什么的", 121.50, 0.870, 0.135, size=64, dur=2.10, ink="deep"),
            ColumnSpec("街上到处都是啊", 123.95, 0.560, 0.200, size=46, dur=1.15),
        ],
    ))

    # =========================================================================
    # Page 6: Chorus 1B (02:05.3 – 02:15.5) — 实测原版: 131.75s~135.5s 3.75秒柔和淡出
    # =========================================================================
    pages.append(PageSpec(
        name="chorus1b",
        t_start=125.30,
        t_end=135.50,
        zoom_rate=0.022,
        fade_out=3.75,
        columns=[
            ColumnSpec("你什么错都没有，", 125.35, 0.560, 0.185, size=54, dur=1.95, ink="deep"),
            ColumnSpec("你什么错都没有。", 127.50, 0.440, 0.275, size=54, dur=2.35, ink="deep"),
        ],
    ))

    # =========================================================================
    # Interlude 2: 134.8s – 146.0s (空白留白)
    # =========================================================================

    # =========================================================================
    # Page 7–12: Verse 2 & Pre-Chorus 2 (02:26.0 – 03:14.5) — 交错慢淡出，还原原版多列留白共存感
    # =========================================================================
    pages.append(PageSpec(
        name="verse2a",
        t_start=146.0,
        t_end=153.80,
        zoom_rate=0.018,
        fade_out=2.60,
        columns=[
            ColumnSpec("到头来，我们都未曾被任何人爱过。", 146.10, 0.500, 0.115, size=44, dur=4.10),
        ],
    ))

    pages.append(PageSpec(
        name="verse2b",
        t_start=150.75,
        t_end=160.20,
        zoom_rate=0.018,
        fade_out=2.80,
        columns=[
            ColumnSpec("因为这样讨厌的共同点，", 150.80, 0.615, 0.165, size=44, dur=2.35),
            ColumnSpec("我们轻易地就相信了彼此。", 153.45, 0.390, 0.255, size=44, dur=2.95),
        ],
    ))

    pages.append(PageSpec(
        name="verse2c",
        t_start=156.75,
        t_end=170.50,
        zoom_rate=0.018,
        fade_out=2.80,
        columns=[
            ColumnSpec("握住你的手时，微弱的颤抖已然消失，", 156.80, 0.665, 0.105, size=42, dur=4.85),
            ColumnSpec("不被任何人束缚的二人，", 162.05, 0.395, 0.185, size=44, dur=2.05),
            ColumnSpec("沿着铁轨走了起来。", 164.35, 0.295, 0.285, size=44, dur=2.55),
        ],
    ))

    pages.append(PageSpec(
        name="prechorus2a",
        t_start=167.20,
        t_end=175.80,
        zoom_rate=0.018,
        fade_out=2.60,
        columns=[
            ColumnSpec("偷了钱，两个人一起逃亡，", 167.25, 0.595, 0.175, size=44, dur=2.35),
            ColumnSpec("仿佛哪里都能去得了。", 169.95, 0.415, 0.245, size=44, dur=2.40),
        ],
    ))

    pages.append(PageSpec(
        name="prechorus2b",
        t_start=172.60,
        t_end=181.20,
        zoom_rate=0.018,
        fade_out=2.60,
        columns=[
            ColumnSpec("事到如今，我们之间", 172.65, 0.605, 0.185, size=44, dur=2.60),
            ColumnSpec("已经没有什么好害怕的了。", 175.60, 0.405, 0.245, size=44, dur=2.00),
        ],
    ))

    pages.append(PageSpec(
        name="prechorus2c",
        t_start=177.75,
        t_end=194.5,
        zoom_rate=0.020,
        fade_out=2.00,
        columns=[
            ColumnSpec("额头上的汗也好，掉落的眼镜也好，", 177.80, 0.720, 0.140, size=42, dur=2.40),
            ColumnSpec("「事到如今都无所谓了。", 180.50, 0.555, 0.190, size=46, dur=2.25),
            ColumnSpec("失群之人的小小的", 183.00, 0.455, 0.245, size=46, dur=2.35),
            ColumnSpec("逃亡之旅啊。」", 185.60, 0.365, 0.455, size=48, dur=2.40, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 13: Chorus 2A (03:13.8 – 03:35.2)
    # =========================================================================
    pages.append(PageSpec(
        name="chorus2a",
        t_start=193.80,
        t_end=215.95,
        zoom_rate=0.025,
        fade_out=1.10,
        columns=[
            ColumnSpec("「若是梦中那个温柔的、", 193.85, 0.735, 0.135, size=46, dur=2.00),
            ColumnSpec("被所有人喜爱着的主人公，", 196.05, 0.625, 0.135, size=44, dur=2.80),
            ColumnSpec("即便是变得肮脏的我们，", 199.10, 0.515, 0.175, size=46, dur=2.55),
            ColumnSpec("也不会抛弃、会好好拯救吧。」", 201.95, 0.415, 0.145, size=44, dur=2.20),
            ColumnSpec("「那种梦早就扔掉了。", 204.45, 0.300, 0.155, size=56, dur=1.75, ink="deep"),
            ColumnSpec("看看这现实吧。", 206.45, 0.210, 0.225, size=60, dur=2.45, ink="deep"),
            ColumnSpec("所谓幸福二字本就不存在，", 210.05, 0.110, 0.125, size=56, dur=1.65, ink="deep"),
            ColumnSpec("至今为止的人生里你不是早就明白了吗。", 211.85, 0.855, 0.085, size=48, dur=2.95, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 14: Chorus 2B (03:35.15 – 03:55.5) — 实测原版: 231.75s~235.5s 3.75秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="chorus2b",
        t_start=215.15,
        t_end=235.5,
        zoom_rate=0.017,
        fade_out=3.75,
        linear_fade=False,
        columns=[
            ColumnSpec("自己什么错都没有，", 215.20, 0.560, 0.185, size=52, dur=2.25, ink="deep"),
            ColumnSpec("谁肯定都是这么想的。」", 217.70, 0.440, 0.265, size=52, dur=2.80, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 15: Bridge A (03:56.3 – 04:06.75) — 实测原版: 245.75s~246.75s 1.0秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="bridge_a",
        t_start=236.30,
        t_end=246.75,
        zoom_rate=0.022,
        fade_out=1.00,
        columns=[
            ColumnSpec("向着漫无目的彷徨着的蝉群，", 236.35, 0.695, 0.115, size=46, dur=2.30),
            ColumnSpec("向着连水也喝光、摇晃起来的视野，", 238.90, 0.565, 0.105, size=44, dur=2.50),
            ColumnSpec("向着疯狂逼近的众鬼的怒号，", 241.65, 0.435, 0.165, size=46, dur=2.35),
            ColumnSpec("像笨蛋一样欢闹着，", 244.25, 0.305, 0.195, size=48, dur=1.60),
        ],
    ))

    # =========================================================================
    # Page 16: Bridge B (04:06.15 – 04:16.2) — 与横排大字交叉叠化淡出
    # =========================================================================
    pages.append(PageSpec(
        name="bridge_b",
        t_start=246.15,
        t_end=256.20,
        zoom_rate=0.022,
        fade_out=1.20,
        columns=[
            ColumnSpec("直到你突然掏出了小刀。", 246.20, 0.500, 0.145, size=56, dur=1.75, ink="deep"),
            ColumnSpec("「因为你一直陪在身边，", 248.15, 0.665, 0.155, size=48, dur=2.25),
            ColumnSpec("我才能走到今天。", 250.65, 0.340, 0.225, size=50, dur=1.70),
            ColumnSpec("所以已经够了。", 252.50, 0.785, 0.185, size=50, dur=1.15),
            ColumnSpec("已经够了。」", 253.80, 0.215, 0.245, size=52, dur=0.85, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 17: Horizontal Climax (04:15.0 – 04:20.8) — 实测原版电影级重击：
    # 超大号 155px 撑爆屏幕 + 0.20s 瞬间满墨压入 + zoom_rate=0.135 剧烈拉远抽离 + 2.3s 消散
    # =========================================================================
    pages.append(PageSpec(
        name="bridge_horizontal",
        t_start=254.95,
        t_end=260.80,
        zoom_rate=0.135,
        fade_out=2.30,
        columns=[
            ColumnSpec(
                "「死掉的人只有我就够了」",
                255.00,
                0.500,
                0.500,
                size=185,
                dur=2.95,
                reveal_dur=0.22,
                ink="deep",
                orientation="horizontal",
                letter_spacing=0.08,
            ),
        ],
    ))

    # =========================================================================
    # Cicada Silence: 260.8s – 267.4s (彻底空白静默)
    # =========================================================================

    # =========================================================================
    # Page 18: Breakdown (04:27.4 – 04:44.0) — 实测原版: 0.45s 利落齐出, 280.5s~284s 3.5秒缓缓淡出
    # =========================================================================
    pages.append(PageSpec(
        name="breakdown",
        t_start=267.40,
        t_end=284.00,
        zoom_rate=0.019,
        fade_out=3.50,
        columns=[
            ColumnSpec("然后，你划开了自己的脖子。", 267.45, 0.675, 0.165, size=40, dur=None, reveal_dur=0.45, scramble=False),
            ColumnSpec("宛如某部电影里的一个场景。", 267.45, 0.605, 0.185, size=40, dur=None, reveal_dur=0.45, scramble=False),
            ColumnSpec("仿佛在做一场白日梦。", 267.45, 0.535, 0.185, size=40, dur=None, reveal_dur=0.45, scramble=False),
            ColumnSpec("回过神来时，我已经被抓住了。", 267.45, 0.465, 0.185, size=40, dur=None, reveal_dur=0.45, scramble=False),
            ColumnSpec("无论哪里都找不到你的身影。", 267.45, 0.395, 0.185, size=40, dur=None, reveal_dur=0.45, scramble=False),
            ColumnSpec("唯独你，不知去向了何处。", 267.45, 0.325, 0.185, size=40, dur=None, reveal_dur=0.45, scramble=False),
        ],
    ))

    # =========================================================================
    # Page 19: Final Chorus A (04:43.4 – 05:04.05)
    # =========================================================================
    pages.append(PageSpec(
        name="final_chorus_a",
        t_start=283.40,
        t_end=304.80,
        zoom_rate=0.027,
        fade_out=1.15,
        columns=[
            ColumnSpec("然后时间逐渐流逝，", 283.45, 0.500, 0.125, size=62, dur=1.80, ink="deep"),
            ColumnSpec("只是炎热的夏日一天天过去。", 285.15, 0.675, 0.125, size=48, dur=2.70),
            ColumnSpec("家人和班里的家伙们都还在，", 288.10, 0.345, 0.145, size=50, dur=2.30),
            ColumnSpec("不知为何唯独你不见了踪影。", 290.60, 0.235, 0.155, size=50, dur=2.65),
            ColumnSpec("回想起了那个夏日。", 293.55, 0.775, 0.130, size=50, dur=2.00),
            ColumnSpec("我直到今天也在歌唱着。", 295.75, 0.855, 0.150, size=50, dur=2.70),
            ColumnSpec("我一直在寻找着你啊。", 298.75, 0.135, 0.125, size=64, dur=2.30, ink="deep"),
            ColumnSpec("我还有想对你说的话啊。", 301.25, 0.905, 0.105, size=60, dur=2.45, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 20: Final Chorus B (05:04.0 – 05:23.75) — 实测原版: 322.75s~323.75s 1.0秒淡出
    # =========================================================================
    pages.append(PageSpec(
        name="final_chorus_b",
        t_start=304.00,
        t_end=323.75,
        zoom_rate=0.025,
        fade_out=1.00,
        columns=[
            ColumnSpec("在九月末打了个喷嚏，", 304.05, 0.560, 0.125, size=56, dur=2.25, ink="deep"),
            ColumnSpec("六月的气味又一次重演。", 306.55, 0.380, 0.165, size=54, dur=2.35),
            ColumnSpec("你的笑容，", 309.15, 0.705, 0.275, size=48, dur=1.10),
            ColumnSpec("你的天真无邪，", 310.45, 0.245, 0.255, size=48, dur=1.20),
            ColumnSpec("在脑海之中已然饱和。", 311.80, 0.475, 0.125, size=66, dur=2.55, ink="deep"),
            ColumnSpec("谁都没有错。", 314.65, 0.635, 0.145, size=54, dur=2.20, ink="deep"),
            ColumnSpec("你什么错都没有，", 317.15, 0.315, 0.165, size=54, dur=2.45, ink="deep"),
            ColumnSpec("已经可以了，", 319.90, 0.825, 0.135, size=72, dur=0.80, ink="deep"),
            ColumnSpec("全都抛到脑后吧。", 320.75, 0.165, 0.125, size=68, dur=1.65, ink="deep"),
        ],
    ))

    # =========================================================================
    # Page 21: Final Whisper (05:22.6 – 05:45.5) — 实测原版: 唱完即开始整整 18 秒漫长线性渐隐消散
    # =========================================================================
    pages.append(PageSpec(
        name="final_whisper",
        t_start=322.60,
        t_end=345.5,
        zoom_rate=0.014,
        fade_out=18.5,
        linear_fade=True,
        columns=[
            ColumnSpec("你那时是想听到这句话吧？　对吧？", 322.65, 0.500, 0.135, size=40, dur=4.35),
        ],
    ))

    # =========================================================================
    # Page 22: Outro Credits (05:48.0 – 06:10.0) — 实测原版: 348s 1.6s淡入 -> 349.6s 起整整 20 秒漫长线性渐隐
    # =========================================================================
    pages.append(PageSpec(
        name="outro_credits",
        t_start=348.0,
        t_end=370.0,
        zoom_rate=0.011,
        fade_out=20.2,
        linear_fade=True,
        columns=[
            ColumnSpec("那个夏日已然饱和。　　神绮一织", 348.0, 0.500, 0.195, size=38, dur=None, reveal_dur=1.6, scramble=False),
        ],
    ))

    return pages


if __name__ == "__main__":
    ps = build_pages()
    total_cols = sum(len(p.columns) for p in ps)
    print(f"Loaded {len(ps)} pages, {total_cols} columns.")
    for p in ps:
        print(f"  [{p.t_start:6.1f}s - {p.t_end:6.1f}s] {p.name:18s} ({len(p.columns)} cols)")
