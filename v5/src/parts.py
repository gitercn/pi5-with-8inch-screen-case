"""v5 铝护角 + 3D 打印前框: 护角与 v4 完全相同, 正面加一圈前框压住玻璃边并填满露边 (单位 mm)

坐标与 v2 相同: 从屏背面看, 玻璃左下角为原点, 排线接口在右, z 从玻璃正面向后。
用法: python parts.py, 输出到 ../output
"""
import math
from pathlib import Path
import cadquery as cq

GW, GH = 194.0, 119.0
STUD_Z, PCB_T = 11.6, 1.4
CORNER = [(x, y) for x in (14.55, 184.55) for y in (7.0, 112.0)]

# ---- 树莓派罩 (3D 打印) ----
STANDOFF = 20.0                         # M2.5 铜柱长度
ROOF_IN = STUD_Z + PCB_T + STANDOFF     # 罩内顶贴在铜柱上
ROOF, WALL = 2.4, 2.2
CX0, CX1 = 51.6, 151.4                  # 99.8 长, 上限 100
CY0, CY1 = 26.0, 90.2
POSTS = [(78.0, 35.0), (136.0, 35.0), (78.0, 84.0)]   # 第 4 孔 (136,84) 上方有 DSI 排线, 不能装铜柱
BAY_X, BAY_Y0, BAY_Y1 = 141.5, 47.0, 76.0             # SD 卡 / 电源键缺口

# ---- 铝支脚 (CNC) ----
FT = 8.0             # 板厚
TILT = 15.0
BASE = 84.0          # 着地长度, 斜放在 80x80 内; 再长则装夹面占比低于 40%
SLOT = 13.2          # 槽宽: 前框正面到屏背凸台 12.0 + 两侧软垫
LIP_H, BACK_H, LIP_T = 5.0, 17.0, 5.0
PH, PV = 7.0, 15.0
ROD_D = 4.4          # M4 过孔
RODS = [(12.0, 6.0), (36.0, 14.0), (76.0, 8.0)]
SPAN = 78.0          # 两脚中心距
PAD = 1.0            # 槽内软垫


# ---- 护角 (CNC, 每件 80x80x8 以内; A、B 两款互为镜像, 各 2 件) ----
FG = 0.4             # 玻璃每边间隙
FW = 3.0             # 壁厚
LEG = 79.8           # 长边方向总长 (免费上限 80)
SHORT = 29.0         # 短边方向总长; 再长则装夹面占比低于 40%
WEB = 1.2            # 套在螺柱外的压板厚
WEB_Z = 7.5          # 压板底面, 背板为 7.4
TOP_Z = WEB_Z + WEB
STUD_HOLE = 4.8      # 螺柱外径 4.2
# ---- 前框 (3D 打印, 一整圈) ----
LIP_GAP = 0.5        # 前框与玻璃正面的间隙, 不压触摸屏
LIP = 1.3            # 压边厚
FRONT_Z = -LIP_GAP - LIP
OVER = 2.5           # 压边盖住玻璃的宽度 (黑边最窄 5.38)
TAPE = 0.2           # 前框与护角正面之间的双面胶
END_GAP = 0.3        # 填边段与护角端面的间隙
SEAT_N = 0.5 - FRONT_Z   # 支脚槽前壁到玻璃正面: 软垫 0.5 + 前框
SPACER = 3.0         # M5 垫柱: 套在螺柱外, 把压板压在背板上


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)))


def pi_x(u): return 139.5 - u
def pi_y(v): return 87.5 - v


def build_cover():
    top = ROOF_IN + ROOF
    s = (box(CX0, CX1, CY0, CY1, 7.9, top).edges("|Z").fillet(4.0).faces(">Z").edges().chamfer(1.5))
    s = s.cut(box(CX0 + WALL, CX1 + 1, CY0 + WALL, CY1 - WALL, 0, ROOF_IN).edges("|Z and <X").fillet(1.8))
    s = s.cut(box(139.0, CX1 + 1, 0, GH, 0, 13.5))                      # 避开背板凸台和接口
    s = s.cut(box(CX0 - 1, CX0 + WALL + 2, 31.0, 86.5, 0, 29.8))        # USB / 网口
    s = s.cut(box(92.5, 135.5, CY1 - WALL - 1, CY1 + 1, 0, 19.5))       # USB-C / HDMI
    s = s.cut(box(BAY_X, CX1 + 1, BAY_Y0, BAY_Y1, 0, 50))
    s = s.cut(cq.Workplane("XY").pushPoints(POSTS).circle(1.45).extrude(50))
    s = s.cut(cq.Workplane("XY", origin=(0, 0, ROOF_IN - 1))
              .pushPoints([(63 + 5.5 * i, 59.5) for i in range(14)]).slot2D(36, 2.5, 90).extrude(10))
    for i in range(14):
        x = 63 + 5.5 * i
        s = s.cut(box(x - 1.25, x + 1.25, CY0 - 1, CY0 + WALL + 1, 15, 29))
    return s


def build_corner(mirror=False):
    """A 款位于左下角; mirror=True 为 B 款, 位于右下角。"""
    o = -FG - FW
    y1 = o + SHORT
    z0 = TOP_Z - 8.0
    s = box(o, o + LEG, o, y1, z0, TOP_Z).edges("|Z and <X and <Y").fillet(4.0)
    s = s.cut(box(-FG, GW, -FG, GH, -5, WEB_Z).edges("|Z and <X and <Y").fillet(2.4))
    # 压板: 角部包住螺柱, 沿长边留 4.8 宽的筋 (加强筋从 y=6.7 开始)
    s = s.cut(box(18.3, GW, 4.8, GH, -5, 50)).cut(box(-FG, GW, 18.8, GH, -5, 50))
    s = s.edges("|Z").edges(cq.selectors.NearestToPointSelector((18.3, 4.8, TOP_Z))).fillet(1.5)
    s = s.cut(cq.Workplane("XY").center(12.0, 7.0).slot2D(5.1 + STUD_HOLE, STUD_HOLE).extrude(50))
    return s.mirror("YZ", (GW / 2, 0, 0)) if mirror else s


def build_bezel():
    """前框: 从正面套上, 用双面胶粘在 4 个护角正面; 填边段补满护角之间的空档"""
    o = -FG - FW
    s = box(o, GW - o, o, GH - o, FRONT_Z, TOP_Z).edges("|Z").fillet(4.0)
    s = s.faces("<Z").edges().chamfer(0.6)
    s = s.cut(box(-FG, GW + FG, -FG, GH + FG, -LIP_GAP, 50).edges("|Z").fillet(2.4))
    s = s.cut(box(OVER, GW - OVER, OVER, GH - OVER, -5, 50).edges("|Z").fillet(1.5))
    e, z = END_GAP, TOP_Z - 8.0 - TAPE
    for x0, x1 in ((o - 1, o + LEG + e), (GW - o - LEG - e, GW - o + 1)):     # 给护角让位
        for y0, y1 in ((o - 1, o + SHORT + e), (GH - o - SHORT - e, GH - o + 1)):
            s = s.cut(box(x0, x1, y0, y1, z, 50))
    return s


def clamp_down(part):
    """翻面 (旋转, 不是镜像): 整面平的压板侧朝下, 供真空吸盘装夹"""
    p = part.rotate((0, 0, 0), (1, 0, 0), 180)
    b = p.val().BoundingBox()
    return p.translate((-b.xmin, -b.ymin, -b.zmin))


def clamp_ratio(part):
    """底部平面面积 / 包围盒面积, 嘉立创要求 >= 35%"""
    b = part.val().BoundingBox()
    return sum(f.Area() for f in part.faces("<Z").vals()) / (b.xlen * b.ylen)


def mate(part):
    """绕屏中心转 180 度"""
    return part.rotate((GW / 2, GH / 2, 0), (GW / 2, GH / 2, 1), 180)


def q(n, t):
    """屏坐标 (n 向后, t 沿屏向上) -> 支脚平面 (h 向后, v 向上)"""
    a = math.radians(TILT)
    return (PH + n * math.cos(a) + t * math.sin(a), PV - n * math.sin(a) + t * math.cos(a))


def build_foot():
    back = q(SLOT + 6, BACK_H)
    pts = [(0, 0), (BASE, 0), (BASE, 12), (BASE - 10, back[1]), back, q(SLOT, BACK_H), q(SLOT, 0), q(0, 0), q(0, LIP_H), q(-LIP_T, LIP_H), (0, 8)]
    s = cq.Workplane("XY").polyline(pts).close().extrude(FT)
    for p in (q(SLOT, 0), q(0, 0)):                     # 内角留刀具圆角
        s = s.edges(cq.selectors.NearestToPointSelector((p[0], p[1], FT / 2))).fillet(1.6)
    return s.cut(cq.Workplane("XY").pushPoints(RODS).circle(ROD_D / 2).extrude(FT))


def flat_foot(foot):
    """在板面内旋转: 外接矩形不超过 79.7, 且面积最小 (真空吸盘装夹面占比最大)"""
    def ext(a):
        b = foot.rotate((0, 0, 0), (0, 0, 1), a).val().BoundingBox(0.01)
        return b.xlen * b.ylen if max(b.xlen, b.ylen) <= 79.7 else 1e9
    a = min((x / 2 for x in range(-120, 1)), key=ext)
    f = foot.rotate((0, 0, 0), (0, 0, 1), a)
    b = f.val().BoundingBox()
    return f.translate((-b.xmin, -b.ymin, 0))


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "output"
    out.mkdir(exist_ok=True)
    for name, s, rho in (("pi-cover-3dprint", build_cover(), 1.01), ("front-bezel-3dprint", build_bezel(), 1.01), ("foot-cnc-x2", flat_foot(build_foot()), 2.7),
                         ("corner-A-x2", clamp_down(build_corner()), 2.7),
                         ("corner-B-x2", clamp_down(build_corner(True)), 2.7)):
        cq.exporters.export(s, str(out / f"{name}.step"))
        if "print" in name:
            cq.exporters.export(s, str(out / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
        b, v = s.val().BoundingBox(), s.val().Volume() / 1000
        print(f"{name}: solids={s.solids().size()} valid={s.val().isValid()} "
              f"size={b.xlen:.2f}x{b.ylen:.2f}x{b.zlen:.2f} vol={v:.1f}cm3 mass={v*rho:.0f}g" + ("" if "print" in name else f" clamp={clamp_ratio(s):.1%}"))
