"""v3 免费打样版: 1 个 3D 打印罩 + 2 个相同的 CNC 铝支脚 + 2 个相同的包边半框 (单位 mm)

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
SLOT = 12.4          # 槽宽: 包边前沿到屏背凸台 10.6 + 两侧软垫
LIP_H, BACK_H, LIP_T = 5.0, 17.0, 5.0
PH, PV = 7.0, 15.0
ROD_D = 4.4          # M4 过孔
RODS = [(12.0, 6.0), (36.0, 14.0), (76.0, 8.0)]
SPAN = 78.0          # 两脚中心距
PAD = 1.0            # 槽内软垫


# ---- 包边半框 (两件相同, 绕屏中心转 180 度对扣) ----
FG = 0.4             # 玻璃每边间隙
FWX, FWY = 2.4, 3.0  # 短边 / 长边壁厚 (总长须 <= 200)
FRONT = 0.4          # 比玻璃正面高出, 屏朝下放时玻璃不着地
RIM_Z = 9.0          # 薄壁高度, 支脚和 USB-C 插头从这里经过
FTAB = 2.5           # 锁螺丝处的底厚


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


def build_frame():
    x0, x1, y0, y1 = -FG - FWX, GW + FG + FWX, -FG - FWY, GH / 2 - 0.2
    top = STUD_Z + FTAB
    s = box(x0, x1, y0, y1, -FRONT, top).edges("|Z and <Y").fillet(4.0)
    # 正面: 容纳玻璃和背板; 背面: 中段全部挖通
    s = s.cut(box(-FG, GW + FG, -FG, GH, -5, STUD_Z).edges("|Z and <Y").fillet(2.4))
    s = s.cut(box(22, GW - 22, -FG, GH, -5, 50)).cut(box(-FG, GW + FG, 14, GH, -5, 50))
    # 两角锁螺丝处以外, 壁高降到 RIM_Z
    s = s.cut(box(22, GW - 22, -50, GH, RIM_Z, 50)).cut(box(-50, GW + 50, 14, GH, RIM_Z, 50))
    # 长孔同时兼容 14.55 / 9.45 两种孔距, 所以两件可以完全相同
    for x in (12.0, GW - 12.0):
        s = s.cut(cq.Workplane("XY").center(x, 7.0).slot2D(5.1 + 2.9, 2.9).extrude(50))
    return s


def mate(frame):
    """第二件: 绕屏中心转 180 度"""
    return frame.rotate((GW / 2, GH / 2, 0), (GW / 2, GH / 2, 1), 180)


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
    for name, s, rho in (("pi-cover-3dprint", build_cover(), 1.01), ("foot-cnc-x2", flat_foot(build_foot()), 2.7),
                         ("frame-half-x2", build_frame(), 2.7)):
        cq.exporters.export(s, str(out / f"{name}.step"))
        if "foot" not in name:
            cq.exporters.export(s, str(out / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
        b, v = s.val().BoundingBox(), s.val().Volume() / 1000
        print(f"{name}: solids={s.solids().size()} valid={s.val().isValid()} "
              f"size={b.xlen:.2f}x{b.ylen:.2f}x{b.zlen:.2f} vol={v:.1f}cm3 mass={v*rho:.0f}g")
