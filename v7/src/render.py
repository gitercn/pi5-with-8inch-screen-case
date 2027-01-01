"""渲染预览图到 ../output/preview.png。"""
import math
from pathlib import Path
import vtk
from case import *

OUT = Path(__file__).resolve().parent.parent / "output"
BLUE, GREY, DARK, GREEN = (.45, .6, .75), (.8, .78, .72), (.08, .08, .1), (.2, .55, .3)


def actor(shape, color):
    v, t = shape.tessellate(0.1, 0.2)
    pts, cells = vtk.vtkPoints(), vtk.vtkCellArray()
    for p in v: pts.InsertNextPoint(p.x, p.y, p.z)
    for f in t:
        cells.InsertNextCell(3)
        for i in f: cells.InsertCellPoint(i)
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(25); n.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*color)
    return a


a_case, (b_case, bezel) = build_a(), build_b()
stand, q = build_stand()
ORANGE = (.85, .55, .3)
# 简化的屏和 Pi, 只用于示意
mock = [(box(0, GW, 0, GH, 0, 1.1), DARK),
        (box(10.59, 183.41, 5.38, 113.62, -0.1, 0), (.3, .45, .6)),
        (box(6.4, 192.7, 1.1, 117.9, 1.1, 7.4), (.75, .75, .78)),
        (box(54.5, 139.5, 31.5, 87.5, 11.6, 13.1), GREEN),
        (box(136, 140.2, 66.8, 71.4, 13.1, 16), (.9, .9, .9)),
        (box(126, 141.2, 54, 65, 10.4, 11.3), (.9, .3, .2))]
for v, w, h in ((47, 14, 29), (29.1, 14, 29), (10.2, 16, 27)):
    mock.append((box(pi_x(88), pi_x(68), pi_y(v) - w / 2, pi_y(v) + w / 2, 13.1, h), (.85, .85, .85)))
A = mock + [(a_case, BLUE)]
B = mock + [(b_case, BLUE), (bezel, ORANGE)]
move = lambda items, dz: [(w.translate((0, 0, dz)), c) for w, c in items]


def seated(items, wall, front, portrait):
    a, m = math.radians(TILT), GAP + wall
    pl = cq.Plane(origin=(STAND_W / 2,) + q(0.3 - front, 0.02), xDir=(-1, 0, 0), normal=(0, math.cos(a), -math.sin(a)))
    r = [(stand, GREY)]
    for w, col in items:
        w = (w.rotate((0, 0, 0), (0, 0, 1), -90).translate((-GH / 2, GW + m, 0)) if portrait
             else w.translate((-GW / 2, m, 0)))
        r.append((cq.Workplane(obj=w.val().moved(pl.location)), col))
    return r


def section(items):
    """下边缘剖面, 看外框与玻璃的高低"""
    return [(w.intersect(box(60, 64, -20, 16, -5, 16)), c) for w, c in items if w.intersect(box(60, 64, -20, 16, -5, 16)).solids().size()]


SEC = ((1, 0, 0), (0, 0, -1))
scenes = [(seated(A, WALL_A, -RIM, False), (-.5, -1, .45), (0, 0, 1)), (mock[:0] + move([(a_case, BLUE)], 40) + mock, (.7, .4, -.9), (0, 1, 0)), (section(A), *SEC),
          (seated(B, WALL_B, FRONT_B, False), (-.5, -1, .45), (0, 0, 1)), (move([(b_case, BLUE)], 45) + mock + move([(bezel, ORANGE)], -35), (.7, .4, -.9), (0, 1, 0)), (section(B), *SEC)]
win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(8); win.SetSize(1800, 1200)
for i, (items, d, up) in enumerate(scenes):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    col, row = i % 3, i // 3
    ren.SetViewport(col / 3, .5 - row / 2, (col + 1) / 3, 1 - row / 2)
    for w, color in items: ren.AddActor(actor(w.val(), color))
    win.AddRenderer(ren)
    cam = ren.GetActiveCamera(); cam.SetFocalPoint(0, 0, 0); cam.SetPosition(*d); cam.SetViewUp(*up)
    ren.ResetCamera(); cam.Zoom(1.0); ren.ResetCameraClippingRange()
win.Render()
f = vtk.vtkWindowToImageFilter(); f.SetInput(win); f.ReadFrontBufferOff()
o = vtk.vtkPNGWriter(); o.SetFileName(str(OUT / "preview.png")); o.SetInputConnection(f.GetOutputPort()); o.Write()
