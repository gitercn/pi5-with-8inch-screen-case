"""微雪 8-DSI-LCD-A + Raspberry Pi 5 台阶式后壳(参数化, 单位 mm)

坐标: 从屏背面看, 玻璃左下角为 (0,0), x 向右, y 向上, z 从玻璃正面指向背后。
屏的排线接口在右侧, USB/网口朝左, USB-C/HDMI 朝上。
用法: python case.py [输出目录], 默认写到 ../output
"""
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
WALL = 2.4           # 侧壁厚
FLOOR = 2.5          # 薄边底厚
SCREW_D = 2.9        # M2.5 过孔
ROOF_IN = 33.5       # 鼓包内顶高度
ROOF = 2.4           # 鼓包顶厚
HX0, HX1 = 51.6, 160.0   # 鼓包外形 x (左侧与 USB/网口端面齐平)
HY0, HY1 = 21.6, 90.2    # 鼓包外形 y
HWALL = 2.2

TRAY_TOP = STUD_Z + FLOOR
HUMP_TOP = ROOF_IN + ROOF


# Pi 图纸坐标 (u: 距 SD 卡侧板边, v: 距 USB-C 侧板边) -> 壳体坐标
def pi_x(u): return 139.5 - u
def pi_y(v): return 87.5 - v


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def build():
    m = GAP + WALL
    tray = (box(-m, GW + m, -m, GH + m, 0, TRAY_TOP)
            .edges("|Z").fillet(GR + m)
            .faces(">Z").edges().chamfer(1.0))
    pocket = (box(-GAP, GW + GAP, -GAP, GH + GAP, -1, STUD_Z)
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

    # 固定孔
    s = s.cut(cq.Workplane("XY").pushPoints(CORNER).circle(SCREW_D / 2).extrude(40))

    # 散热: 顶面 + 下侧壁 + 右侧壁
    s = s.cut(cq.Workplane("XY", origin=(0, 0, ROOF_IN - 1))
              .pushPoints([(66 + 5.5 * i, 56) for i in range(14)])
              .slot2D(44, 2.5, 90).extrude(10))
    for i in range(14):
        x = 66 + 5.5 * i
        s = s.cut(box(x - 1.25, x + 1.25, HY0 - 1, HY0 + HWALL + 1, 17, 30))
    for i in range(8):
        y = 36 + 5.5 * i
        s = s.cut(box(HX1 - HWALL - 1, HX1 + 1, y - 1.25, y + 1.25, 17, 30))
    return s


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "output"
    s = build()
    cq.exporters.export(s, str(out / "8dsi-pi5-case.step"))
    cq.exporters.export(s, str(out / "8dsi-pi5-case.stl"), tolerance=0.03, angularTolerance=0.15)
    b, v = s.val().BoundingBox(), s.val().Volume() / 1000
    print(f"solids={s.solids().size()} valid={s.val().isValid()} "
          f"size={b.xlen:.1f}x{b.ylen:.1f}x{b.zlen:.1f} vol={v:.1f}cm3 PETG={v*1.27:.0f}g")
