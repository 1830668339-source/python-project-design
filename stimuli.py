from psychopy import visual

MEM_POS_L = (-200, 0)
MEM_POS_R = (200, 0)
SEARCH_TOP = (0, 200)
SEARCH_BOTTOM = (0, -200)
STIM_SIZE = 120
FIX_SIZE = 40

class Stimulus:
    def __init__(self, color, pos, size):
        self.color = color
        self.pos = pos          # 像素，相对窗口中心
        self.size = size        # 像素
        self.psycho_stim = None

    def build(self, win):
        raise NotImplementedError

    def draw(self):
        self.psycho_stim.draw()


class ColorPatch(Stimulus):
    """纯色方块：记忆项、记忆探测色块。size 为边长（像素）。"""

    def build(self, win):
        self.psycho_stim = visual.Rect(
            win,
            width=self.size,
            height=self.size,
            fillColor=self.color,
            lineColor=None,
            pos=self.pos,
        )

class GapSquare(Stimulus):
    def __init__(self, color, pos=(0, 0), size=STIM_SIZE, gap_dir="up", bg_color="gray"):
        super().__init__(color, pos, size)
        self.gap_dir = gap_dir
        self.bg_color = bg_color
        self.mask_outer = None
        self.mask_inner = None

    def build(self, win):
        # 1. 画实心主方块
        self.psycho_stim = visual.Rect(
            win, width=self.size, height=self.size,
            fillColor=self.color, lineColor=None, pos=self.pos
        )

        half = self.size / 2.0
        
        # 定义缺口尺寸参数 (你可以根据视觉效果微调)
        # 外层宽口：宽度占 50%，深度占 25%
        outer_w = self.size * 0.4
        outer_d = self.size * 0.1
        
        # 内层窄道：宽度占 24%，深度再往里占 25%
        inner_w = self.size * 0.7
        inner_d = self.size * 0.7

        # 定义两个遮罩（外部大矩形，内部小矩形）
        masks = []
        
        if self.gap_dir == "up":
            # 外层遮罩位置：贴着上边缘
            masks.append(((self.pos[0], self.pos[1] + half - outer_d / 2), (outer_w, outer_d)))
            # 内层遮罩位置：继续往下挖
            masks.append(((self.pos[0], self.pos[1] + half - outer_d - inner_d / 2), (inner_w, inner_d)))
        elif self.gap_dir == "down":
            masks.append(((self.pos[0], self.pos[1] - half + outer_d / 2), (outer_w, outer_d)))
            masks.append(((self.pos[0], self.pos[1] - half + outer_d + inner_d / 2), (inner_w, inner_d)))
        elif self.gap_dir == "left":
            masks.append(((self.pos[0] - half + outer_d / 2, self.pos[1]), (outer_d, outer_w)))
            masks.append(((self.pos[0] - half + outer_d + inner_d / 2, self.pos[1]), (inner_d, inner_w)))
        elif self.gap_dir == "right":
            masks.append(((self.pos[0] + half - outer_d / 2, self.pos[1]), (outer_d, outer_w)))
            masks.append(((self.pos[0] + half - outer_d - inner_d / 2, self.pos[1]), (inner_d, inner_w)))
        else:
            raise ValueError(f"未知缺口方向: {self.gap_dir}")

        # 创建两个遮罩矩形（颜色必须与窗口背景色一致，如 'gray'）
        self.mask_outer = visual.Rect(win, width=masks[0][1][0], height=masks[0][1][1], 
                                      fillColor=self.bg_color, lineColor=None, pos=masks[0][0])
        self.mask_inner = visual.Rect(win, width=masks[1][1][0], height=masks[1][1][1], 
                                      fillColor=self.bg_color, lineColor=None, pos=masks[1][0])

    def draw(self):
        self.psycho_stim.draw()
        self.mask_outer.draw()
        self.mask_inner.draw()


class Fixation(Stimulus):
    """注视点十字。size 为字高（像素）。"""

    def __init__(self, color="black", pos=(0, 0), size=40):
        super().__init__(color, pos, size)

    def build(self, win):
        self.psycho_stim = visual.TextStim(
            win,
            text="+",
            color=self.color,
            pos=self.pos,
            height=self.size,
        )


class CueBox(Stimulus):
    """
    size 为边长（像素）。
    """

    def __init__(self, color="black", pos=(0, 0), size=160, line_width=3):
        super().__init__(color, pos, size)
        self.line_width = line_width

    def build(self, win):
        self.psycho_stim = visual.Rect(
            win,
            width=self.size,
            height=self.size,
            fillColor=None,
            lineColor=self.color,
            lineWidth=self.line_width,
            pos=self.pos,
        )