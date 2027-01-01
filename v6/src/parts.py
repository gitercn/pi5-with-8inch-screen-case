"""v6 全 CNC 外框: 前后两层铝件夹合, 接缝错开, M2.5 螺丝从背面拧进前层盲孔 (单位 mm)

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
FT = 6.0             # 板厚 (减薄以缩短加工时间)
TILT = 15.0
BASE = 84.0          # 着地长度, 斜放在 80x80 内; 再长则装夹面占比低于 40%
SLOT = 13.2          # 槽宽: 前框正面到屏背凸台 12.0 + 两侧软垫
LIP_H, BACK_H, LIP_T = 5.0, 17.0, 5.0
PH, PV = 7.0, 15.0
ROD_D = 4.4          # M4 过孔
CB_D, CB_H = 8.8, 2.8  # 外侧沉孔, 容纳 M4 半圆头 (ISO 7380, 头径 7.6 厚 2.2)
POST_L = 70.0        # 两脚之间的 M4 双通六角铜柱, 对边 7
RODS = [(12.0, 6.0), (36.0, 14.0), (76.0, 8.0)]
SPAN = POST_L + FT   # 两脚中心距
PAD = 1.0            # 槽内软垫


# ---- 外框 (CNC, 每件 80x80x8 以内, 全部单面加工, 整面平的一侧朝下) ----
FG = 0.5             # 玻璃每边间隙
FW = 6.0             # 壁宽, 容纳 M2.5 螺丝
O = -FG - FW         # 外沿
LIP_GAP, LIP, OVER = 0.5, 1.3, 2.5   # 压边与玻璃的间隙 / 压边厚 / 压住玻璃的宽度
FRONT_Z = -LIP_GAP - LIP
MID_Z = FRONT_Z + 8.0                # 前后两层的分界
WEB_Z = 7.5                          # 后层压板底面, 背板为 7.4
TOP_Z = MID_Z + 3.6                  # 后层厚 3.6
SEAM = 0.4                           # 相邻两件的接缝
STUD_HOLE = 5.2                      # 螺柱外径 4.2
WASHER = 2.0                         # 2 片 M5 平垫 (各厚 1 mm)
SCREW_D = 3.0                        # 后层 M2.5 过孔
TAP_D, TAP_DEEP = 2.1, 6.3           # 前层 M2.5 攻丝底孔 (盲孔), 正面留 1.7 不穿
SCREW_L = 8.0                        # M2.5 x 8, 从背面装
SC = -FG - FW / 2                    # 螺丝中心线
SEAT_N = 0.5 - FRONT_Z               # 支脚槽前壁到玻璃正面

# 接缝中心 (上边从左往右; 下边由旋转 180 度得到)
F_X, F_Y = (73.5, 120.5), (19.6, 99.4)       # 前层
B_X, B_Y = (27.5, 86.5, 166.5), (59.5,)      # 后层
# 螺丝: 避开支脚 (x 54-62, 132-140); 上边插头下方可以放, 扁头顶面 z 10.6 低于插头 10.95
SX = (22.0, 37.0, 69.0, 78.5, 90.3, 104.0, 115.0, 126.0, 145.0, 158.0, 172.0)
SY = (10.0, 31.0, 50.0, 69.0, 88.0, 109.0)
C0 = -2.25           # 四角螺丝沿对角线内移, 到内外圆角的壁厚都约 2 mm
SCREWS = ([(x, y) for x in (C0, GW - C0) for y in (C0, GH - C0)]
          + [(x, GH - SC) for x in SX] + [(GW - x, SC) for x in SX]
          + [(x, y) for x in (SC, GW - SC) for y in SY])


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


def ring(front):
    """整圈的前层或后层, 之后再切成 8 段"""
    z0, z1 = (FRONT_Z, MID_Z) if front else (MID_Z, TOP_Z)
    s = box(O, GW - O, O, GH - O, z0, z1).edges("|Z").fillet(6.0)
    if front:
        s = s.cut(box(-FG, GW + FG, -FG, GH + FG, -LIP_GAP, 50).edges("|Z").fillet(2.5))
        s = s.cut(box(OVER, GW - OVER, OVER, GH - OVER, -5, 50))
    else:
        s = s.cut(box(-FG, GW + FG, -FG, GH + FG, 0, WEB_Z).edges("|Z").fillet(2.5))
        s = s.cut(box(18.4, GW - 18.4, 6.0, GH - 6.0, 0, 50))        # 长边压板到加强筋之前
        s = s.cut(box(-FG, GW + FG, 18.8, GH - 18.8, 0, 50))         # 短边避开背板凸台
        # 螺柱离屏边左 14.55、右 9.45, 用长孔让同一零件两边通用
        s = s.cut(cq.Workplane("XY").pushPoints([(x, y) for x in (12.0, GW - 12.0) for y in (7.0, 112.0)])
                  .slot2D(5.1 + STUD_HOLE, STUD_HOLE).extrude(50))
    if front:
        return s.cut(cq.Workplane("XY", origin=(0, 0, MID_Z - TAP_DEEP)).pushPoints(SCREWS).circle(TAP_D / 2).extrude(50))
    return s.cut(cq.Workplane("XY").pushPoints(SCREWS).circle(SCREW_D / 2).extrude(50))


def build_frame():
    """返回 {名称: 零件}, 每种 2 件 (另一件绕屏中心转 180 度)"""
    F, B, g, far = ring(True), ring(False), SEAM / 2, 300
    def seg(r, x0, x1, y0, y1): return r.intersect(box(x0, x1, y0, y1, -20, 50))
    y = GH / 2
    return {
        "front-corner-A": seg(F, -far, F_X[0] - g, F_Y[1] + g, far),     # 左上
        "front-corner-B": seg(F, F_X[1] + g, far, F_Y[1] + g, far),      # 右上
        "front-long": seg(F, F_X[0] + g, F_X[1] - g, y, far),
        "front-short": seg(F, -far, 20, F_Y[0] + g, F_Y[1] - g),
        "back-corner-A": seg(B, -far, B_X[0] - g, B_Y[0] + g, far),
        "back-corner-B": seg(B, B_X[2] + g, far, B_Y[0] + g, far),
        "back-long-1": seg(B, B_X[0] + g, B_X[1] - g, y, far),
        "back-long-2": seg(B, B_X[1] + g, B_X[2] - g, y, far),
    }


def lay(name, part):
    """平整面朝下: 前层正面本来就朝下, 后层翻面 (旋转, 不是镜像)"""
    if name.startswith("back"): return clamp_down(part)
    b = part.val().BoundingBox()
    return part.translate((-b.xmin, -b.ymin, -b.zmin))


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


def build_foot(left=False):
    """沉孔在外侧; 从屏正面看, 默认为右脚, left=True 为左脚 (互为镜像)"""
    back = q(SLOT + 6, BACK_H)
    pts = [(0, 0), (BASE, 0), (BASE, 12), (BASE - 10, back[1]), back, q(SLOT, BACK_H), q(SLOT, 0), q(0, 0), q(0, LIP_H), q(-LIP_T, LIP_H), (0, 8)]
    s = cq.Workplane("XY").polyline(pts).close().extrude(FT)
    for p in (q(SLOT, 0), q(0, 0)):                     # 内角留刀具圆角
        s = s.edges(cq.selectors.NearestToPointSelector((p[0], p[1], FT / 2))).fillet(2.1)
    s = s.cut(cq.Workplane("XY").pushPoints(RODS).circle(ROD_D / 2).extrude(FT))
    s = s.cut(cq.Workplane("XY", origin=(0, 0, FT - CB_H)).pushPoints(RODS).circle(CB_D / 2).extrude(CB_H))
    return s.mirror("XY", (0, 0, FT / 2)) if left else s


def flat_foot(foot):
    """在板面内旋转: 外接矩形不超过 79.7, 且面积最小 (真空吸盘装夹面占比最大)"""
    def ext(a):
        b = foot.rotate((0, 0, 0), (0, 0, 1), a).val().BoundingBox(0.01)
        return b.xlen * b.ylen if max(b.xlen, b.ylen) <= 79.7 else 1e9
    a = min((x / 2 for x in range(-120, 121)), key=ext)
    f = foot.rotate((0, 0, 0), (0, 0, 1), a)
    b = f.val().BoundingBox()
    return f.translate((-b.xmin, -b.ymin, 0))


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "output"
    out.mkdir(exist_ok=True)
    items = [("pi-cover-3dprint", build_cover(), 1.01), ("foot-R-x1", flat_foot(build_foot()), 2.7),
             ("foot-L-x1", flat_foot(clamp_down(build_foot(True))), 2.7)]
    items += [(f"{n}-x2", lay(n, p), 2.7) for n, p in build_frame().items()]
    for name, s, rho in items:
        cq.exporters.export(s, str(out / f"{name}.step"))
        if "print" in name:
            cq.exporters.export(s, str(out / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
        b, v = s.val().BoundingBox(), s.val().Volume() / 1000
        print(f"{name}: solids={s.solids().size()} valid={s.val().isValid()} "
              f"size={b.xlen:.2f}x{b.ylen:.2f}x{b.zlen:.2f} vol={v:.1f}cm3 mass={v*rho:.0f}g" + ("" if "print" in name else f" clamp={clamp_ratio(s):.1%}"))
