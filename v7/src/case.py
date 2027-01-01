"""v7 3D 打印外壳, 正面高出玻璃 (参数化, 单位 mm)

方案 A: 一体后壳, 侧壁比玻璃高 1.5, 不压玻璃
方案 B: 后壳 + 前框, 前框比玻璃高 1.8, 并盖住玻璃边 2.5

坐标: 从屏背面看, 玻璃左下角为 (0,0), x 向右, y 向上, z 从玻璃正面指向背后。
屏的排线接口在右侧, USB/网口朝左, USB-C/HDMI 朝上。
用法: python case.py [输出目录], 默认写到 ../output
"""
import math
import sys
from pathlib import Path
import cadquery as cq

# ---- 屏 (来自 8-DSI-LCD-A 尺寸图) ----
GW, GH, GR = 194.0, 119.0, 2.0
STUD_Z = 11.6                               # 螺柱顶面
CORNER = [(x, y) for x in (14.55, 184.55) for y in (7.0, 112.0)]
PI_HOLES = [(x, y) for x in (78.0, 136.0) for y in (35.0, 84.0)]

# ---- 可调参数 ----
GAP = 0.4            # 玻璃每边间隙

# ---- 方案 A ----
WALL_A = 3.0         # 侧壁厚
RIM = 1.5            # 高出玻璃正面

# ---- 方案 B ----
WALL_B = 6.6         # 侧壁厚, 容纳螺丝
LIP_GAP, LIP, OVER = 0.5, 1.3, 2.5   # 压边与玻璃的间隙 / 压边厚 / 盖住玻璃的宽度
FRONT_B = -LIP_GAP - LIP
SPLIT = 6.2          # 前框与后壳的分界
SC, C0 = -3.2, -1.6  # 边上螺丝到玻璃边的距离; 四角螺丝沿对角线的位置
PILOT, PILOT_DEEP = 2.1, 6.3         # 2.6 自攻螺丝底孔, 正面留 1.7 不穿
CLEAR, CB_D, CB_H = 3.0, 5.4, 2.4    # 过孔; 沉孔直径和深度
SCREW_L = 10.0
SCREWS = ([(x, y) for x in (C0, GW - C0) for y in (C0, GH - C0)]
          + [(x, SC) for x in (50, 97, 145)] + [(x, GH - SC) for x in (50, 88, 141)]   # 上边避开插头槽
          + [(x, y) for x in (SC, GW - SC) for y in (40, 79)])

FLOOR = 2.5          # 薄边底厚
SCREW_D = 2.9        # M2.5 过孔
ROOF_IN = 33.5       # 鼓包内顶高度
ROOF = 2.4           # 鼓包顶厚
HX0, HX1 = 51.6, 160.0   # 鼓包外形 x (左侧与 USB/网口端面齐平)
HY0, HY1 = 21.6, 90.2    # 鼓包外形 y
HWALL = 2.2
# 手指槽: 露出 microSD (y 约 54-65) 和电源键 (y 约 69)
BX0, BX1 = 141.5, 166.0
BY0, BY1 = 47.0, 76.0

# ---- 支架 ----
TILT = 18.0          # 后仰角度
STAND_W = 94.0       # 宽度, 竖放时要避开两颗螺丝头, 不要超过 98
STAND_D = 120.0      # 前后深度
LIP_H = 5.0          # 前挡边高度, 不遮显示区 (壳边到显示区 8.2)
BACK_H = 19.0        # 后靠高度, 要低于鼓包 (横放时距壳边 24.4)
SLOT_GAP = 0.6

TRAY_TOP = STUD_Z + FLOOR
HUMP_TOP = ROOF_IN + ROOF


# Pi 图纸坐标 (u: 距 SD 卡侧板边, v: 距 USB-C 侧板边) -> 壳体坐标
def pi_x(u): return 139.5 - u
def pi_y(v): return 87.5 - v


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def build(wall, front):
    """一体后壳, 侧壁从 z=front 开始"""
    m = GAP + wall
    tray = (box(-m, GW + m, -m, GH + m, front, TRAY_TOP)
            .edges("|Z").fillet(GR + m)
            .faces(">Z").edges().chamfer(1.0)
            .faces("<Z").edges().chamfer(0.6))
    pocket = (box(-GAP, GW + GAP, -GAP, GH + GAP, front - 1, STUD_Z)
              .edges("|Z").fillet(GR + GAP))
    hump = (box(HX0, HX1, HY0, HY1, STUD_Z, HUMP_TOP)
            .edges("|Z").fillet(4.0)
            .faces(">Z").edges().chamfer(1.5))
    s = tray.union(hump)

    # 插头让位槽: 左侧 (USB/网口), 上侧 (USB-C/HDMI, 一直通到壳边)
    ux0, uy0, uy1 = 8.0, 30.5, 88.0
    cx0, cx1 = 92.5, 135.5
    s = s.cut(box(ux0, HX0, uy0, uy1, 10.0, 40))
    s = s.cut(box(cx0, cx1, HY1, GH + m + 1, 10.8, 40))
    s = s.cut(pocket)
    # 槽底 (低于薄边, 仍高于背板 7.4 和加强筋 9.4)
    s = s.union(box(ux0 - 1.5, HX0 + 0.5, uy0 - 1.5, uy1 + 1.5, 8.4, STUD_Z + 0.1)
                .cut(box(ux0, HX0 + 1, uy0, uy1, 10.0, 20)))
    s = s.union(box(cx0 - 1.5, cx1 + 1.5, HY1 - 0.5, GH + GAP + 0.1, 9.8, STUD_Z + 0.1)
                .cut(box(cx0, cx1, HY1 - 1, GH + 1, 10.8, 20)))

    # 鼓包内腔
    s = s.cut(box(HX0 + HWALL, HX1 - HWALL, HY0 + HWALL, HY1 - HWALL, 0, ROOF_IN)
              .edges("|Z").fillet(1.8))

    # 左壁向下接到槽底, 让接口之间的立柱两端都有支撑
    s = s.union(box(HX0, HX0 + HWALL, uy0 - 1.5, uy1 + 1.5, 8.4, STUD_Z + 0.1))

    # USB / 网口开口, 朝屏一侧敞开, 壳子才能从背后直接套上
    for v, w in ((47.0, 15.4), (29.1, 15.4), (10.2, 16.8)):
        s = s.cut(box(HX0 - 0.8, HX0 + HWALL + 1, pi_y(v) - w / 2, pi_y(v) + w / 2, 0, 29.8))
    # USB-C + 双 HDMI 共用开口
    s = s.cut(box(cx0, cx1, HY1 - HWALL - 1, HY1 + 0.05, 0, 19.5))

    # 手指槽: 切穿鼓包顶、右壁和薄边, 下侧加隔墙挡住供电线
    s = s.cut(box(BX0, HX1 + 1, BY0, BY1, 0, 50))
    s = s.cut(box(BX0, BX1, BY0, BY1, 0, 50).edges("|Z and >X").fillet(4.0))
    s = s.union(box(BX0, HX1 - HWALL + 0.1, BY0 - HWALL, BY0, STUD_Z, ROOF_IN + 0.1))

    # 固定孔
    s = s.cut(cq.Workplane("XY").pushPoints(CORNER).circle(SCREW_D / 2).extrude(40))

    # 散热: 顶面 + 下侧壁 + 右侧壁
    s = s.cut(cq.Workplane("XY", origin=(0, 0, ROOF_IN - 1))
              .pushPoints([(66 + 5.5 * i, 56) for i in range(14)])
              .slot2D(44, 2.5, 90).extrude(10))
    for i in range(14):
        x = 66 + 5.5 * i
        s = s.cut(box(x - 1.25, x + 1.25, HY0 - 1, HY0 + HWALL + 1, 17, 30))
    for y in (28.5, 34.0, 39.5, 82.0):
        s = s.cut(box(HX1 - HWALL - 1, HX1 + 1, y - 1.25, y + 1.25, 17, 30))
    return s


def build_a():
    return build(WALL_A, -RIM)


def build_b():
    """返回 (后壳, 前框)"""
    m = GAP + WALL_B
    pts = lambda z: cq.Workplane("XY", origin=(0, 0, z)).pushPoints(SCREWS)
    rear = build(WALL_B, 0).intersect(box(-50, 300, -50, 200, SPLIT, 60))
    rear = rear.cut(pts(SPLIT).circle(CLEAR / 2).extrude(20)).cut(pts(TRAY_TOP - CB_H).circle(CB_D / 2).extrude(10))
    f = (box(-m, GW + m, -m, GH + m, FRONT_B, SPLIT).edges("|Z").fillet(GR + m)
         .faces("<Z").edges().chamfer(0.6))
    f = f.cut(box(-GAP, GW + GAP, -GAP, GH + GAP, -LIP_GAP, 20).edges("|Z").fillet(GR + GAP))
    f = f.cut(box(OVER, GW - OVER, OVER, GH - OVER, -5, 20).edges("|Z").fillet(1.5))
    return rear, f.cut(pts(SPLIT - PILOT_DEEP).circle(PILOT / 2).extrude(20))


def build_stand():
    """横竖两用底座。局部坐标: h 向后, v 向上, 沿宽度方向拉伸。"""
    a = math.radians(TILT)
    ph, pv = 6.0, 9.0                      # 壳体前下棱的位置
    def q(n, t):                           # n: 垂直屏面向后, t: 沿屏面向上
        return (ph + n * math.cos(a) + t * math.sin(a),
                pv - n * math.sin(a) + t * math.cos(a))
    g = TRAY_TOP - FRONT_B + SLOT_GAP      # A、B 通用, 按较厚的 B
    ext = lambda pts, w, x: (cq.Workplane("YZ").polyline(pts).close().extrude(w).translate((x, 0, 0)))
    top = q(g + 5, BACK_H)
    cradle = [(0, 0), (q(-3, 0)[0], pv), q(-3, LIP_H), q(0, LIP_H), q(0, 0), q(g, 0),
              q(g, BACK_H), top, (top[0] + 1, 4), (top[0] + 1, 0)]
    s = ext(cradle, STAND_W, 0)
    s = s.union(ext([(0, 0), (STAND_D, 0), (STAND_D, 4), (0, 4)], STAND_W, 0))
    rib = [(top[0] - 4, 2), top, (STAND_D - 15, 4), (STAND_D - 15, 2)]
    for x in (0, STAND_W / 2 - 2.5, STAND_W - 5):
        s = s.union(ext(rib, 5, x))
    s = s.cut(cq.Workplane("XY").pushPoints([(STAND_W / 4 + 1, 74), (STAND_W * 3 / 4 - 1, 74)])
              .rect(26, 56).extrude(10))   # 减重, 也可穿线
    return s, q


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    rear, bezel = build_b()
    for name, s in (("A-case", build_a()), ("B-case", rear), ("B-bezel", bezel), ("stand", build_stand()[0])):
        cq.exporters.export(s, str(out / f"{name}.step"))
        cq.exporters.export(s, str(out / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
        b, v = s.val().BoundingBox(), s.val().Volume() / 1000
        print(f"{name}: solids={s.solids().size()} valid={s.val().isValid()} "
              f"size={b.xlen:.1f}x{b.ylen:.1f}x{b.zlen:.1f} vol={v:.1f}cm3 PETG={v*1.27:.0f}g")


if __name__ == "__main__":
    main()
