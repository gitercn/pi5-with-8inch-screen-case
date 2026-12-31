"""渲染预览图到 ../output/preview.png。"""
import math
from pathlib import Path
import vtk
from parts import *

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


cover, foot = build_cover(), build_foot()
ALU = (.72, .74, .77)
scr = [(box(0, GW, 0, GH, 0, 1.1), DARK), (box(10.59, 183.41, 5.38, 113.62, -0.1, 0), (.3, .45, .6)),
       (box(6.4, 192.7, 1.1, 117.9, 1.1, 7.4), (.8, .8, .83)), (box(141, 193, 19.6, 99.4, 7.4, 10.2), (.75, .75, .78)),
       (box(54.5, 139.5, 31.5, 87.5, 11.6, 13.1), GREEN), (box(136, 140.2, 66.8, 71.4, 13.1, 16), (.95, .95, .95)),
       (box(126, 141.2, 54, 65, 10.4, 11.3), (.9, .3, .2))]
for v, w, h in ((47, 14, 29), (29.1, 14, 29), (10.2, 16, 27)):
    scr.append((box(pi_x(88), pi_x(68), pi_y(v) - w / 2, pi_y(v) + w / 2, 13.1, h), (.85, .85, .85)))
for x, y in CORNER:
    scr.append((cq.Workplane("XY", origin=(x, y, 7.4)).circle(2.1).extrude(4.2), (.6, .6, .6)))
posts = [(cq.Workplane("XY", origin=(x, y, 13)).polygon(6, 5.8).extrude(STANDOFF), (.85, .7, .3)) for x, y in POSTS]
A, B = build_corner(), build_corner(True)
corners = [(A, -30, -30), (B, 30, -30), (mate(A), 30, 30), (mate(B), -30, 30)]
FC = (.85, .55, .3)
full = scr + posts + [(cover, BLUE)] + [(c, FC) for c, _, _ in corners]
bezel = build_bezel(); BZ = (.2, .22, .26)
full.append((bezel, BZ))
exploded = scr + posts + [(cover.translate((0, 0, 45)), BLUE)] + [(c.translate((dx, dy, 0)), FC) for c, dx, dy in corners] + [(bezel.translate((0, 0, -45)), BZ)]
feet = [(cq.Workplane(obj=foot.val().moved(cq.Plane(origin=(x - FT / 2, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0)).location)), ALU)
        for x in (-SPAN / 2, SPAN / 2)]
feet += [(cq.Workplane("YZ", origin=(-50, 0, 0)).center(h, v).circle(2).extrude(100), (.4, .4, .42)) for h, v in RODS]


def seated(portrait):
    a = math.radians(TILT)
    pl = cq.Plane(origin=(0,) + q(SEAT_N, PAD + FW + FG), xDir=(-1, 0, 0), normal=(0, math.cos(a), -math.sin(a)))
    r = list(feet)
    for w, col in full:
        w = (w.rotate((0, 0, 0), (0, 0, 1), -90).translate((-GH / 2, GW, 0)) if portrait else w.translate((-GW / 2, 0, 0)))
        r.append((cq.Workplane(obj=w.val().moved(pl.location)), col))
    return r


scenes = [(full, (.6, .1, 1), (0, 1, 0)), (exploded, (.7, .35, .75), (0, 1, 0)), ([(bezel, BZ)], (.5, -.35, 1), (0, 1, 0)),
          (seated(False), (-.6, -1, .4), (0, 0, 1)), (seated(True), (-.6, -1, .4), (0, 0, 1)), (seated(True), (.8, 1, .5), (0, 0, 1))]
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
