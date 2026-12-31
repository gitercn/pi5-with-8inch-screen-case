"""检查打样限制、干涉、支脚配合与稳定性; 传入目录则另存装配 STL。"""
import sys
import trimesh
from parts import *
OUT = Path(__file__).resolve().parent.parent / "output"
cover, foot = build_cover(), build_foot()
Z = -20      # 向屏侧延伸, 证明罩子能从背后直接套上
hw = {
 'backplate': box(6.36,192.76,1.1,117.9,Z,7.4), 'boss': box(141,193,19.6,99.4,Z,10.2),
 'pcb': box(54.5,139.5,31.5,87.5,Z,13.2), 'sd': box(139.5,141.3,53.9,65.1,Z,12),
 'usb1': box(51.5,69.5,33.3,47.7,Z,29.3), 'usb2': box(51.5,69.5,51.2,65.6,Z,29.3), 'eth': box(51.5,72.5,69.3,85.3,Z,27),
 'usbc': box(pi_x(11.2)-4.6,pi_x(11.2)+4.6,80,88.8,Z,16.5), 'hdmi': box(pi_x(39.2)-3.8,pi_x(25.8)+3.8,80,89.2,Z,16.8),
 'gpio plug': box(125,133,31.5,38,Z,32.8), 'dsi cable': box(84,150,73.3,86,Z,31), 'power key': box(136,140.5,66.8,71.4,Z,16),
 'dsi conn': box(145.6,152,67.8,89.8,Z,13), 'pwr conn': box(145.6,151.4,34.1,42.7,Z,16),
 'usbA plugs': box(12,51.5,32.5,66.4,13,27), 'usbc plug 12.3x7.3': box(pi_x(11.2)-6.15,pi_x(11.2)+6.15,89,140,10.95,18.25),
 'finger 16mm': box(142,175,55,71,14.3,60),
}
for i,(x,y) in enumerate(POSTS):
    hw[f'standoff{i}'] = cq.Workplane("XY",origin=(x,y,13)).polygon(6,5.8).extrude(STANDOFF)
bad = 0
A, B = build_corner(), build_corner(True)
frames = [A, B, mate(A), mate(B)]
def test(a, n, b):
    global bad
    c = a.val().intersect(b.val()).Volume(); bad += c > 1e-3
    if c>1e-3 or '-v' in sys.argv: print(f"{'BAD' if c>1e-3 else 'ok '} {n:20} overlap={c:.3f} gap={a.val().distance(b.val()):.2f}")
for n,p in hw.items(): test(cover, n, p)
# standoffs against the parts on the Pi
for i in range(3):
    for n in ('dsi cable','gpio plug','usb1','usb2','eth','hdmi'): 
        c=hw[f'standoff{i}'].val().intersect(hw[n].val()).Volume()
        if c>1e-3: bad+=1; print('BAD standoff',i,n,c)

panel = box(0,GW,0,GH,0,1.1).union(box(6.36,192.76,1.1,117.9,1.1,7.4)).union(box(141,193,19.6,99.4,7.4,10.2)) \
    .union(box(23.7,175.3,6.7,14.5,7.4,9.4)).union(box(23.7,175.3,104.5,112.4,7.4,9.4)) \
    .union(cq.Workplane("XY",origin=(0,0,7.4)).pushPoints(CORNER).circle(2.1).extrude(4.2))
a = math.radians(TILT)
pl = cq.Plane(origin=(0,)+q(SEAT_N,PAD+FW+FG), xDir=(-1,0,0), normal=(0,math.cos(a),-math.sin(a)))
bez = build_bezel(); print('bezel solids', bez.solids().size()); bad += bez.solids().size()!=1
for n,s in (('glass',box(0,GW,0,GH,0,30).edges("|Z").fillet(2.0)),('cover',cover),('active area',box(10.59,183.41,5.38,113.62,-20,0)),
            ('usbc plug',hw['usbc plug 12.3x7.3']),('usbA plugs',hw['usbA plugs']),('eth',hw['eth'])): test(bez, f'bezel/{n}', s)
for i,f in enumerate(frames): test(bez, f'bezel/frame{i}', f)
for i,f in enumerate(frames): test(bez.translate((0,0,-TAPE)), f'bezel fit-on/frame{i}', f)
bb=bez.val().BoundingBox(); print('bezel size',round(bb.xlen,2),round(bb.ylen,2),round(bb.zlen,2),'glass covered from front by',OVER,'recess',-FRONT_Z)
def seat(w, port):
    w = w.rotate((0,0,0),(0,0,1),-90).translate((-GH/2,GW,0)) if port else w.translate((-GW/2,0,0))
    return cq.Workplane(obj=w.val().moved(pl.location))
# foot plane (h,v) -> world (y,z), extruded along x
def place(xc): return cq.Workplane(obj=foot.val().moved(cq.Plane(origin=(xc-FT/2,0,0),xDir=(0,1,0),normal=(1,0,0)).location))
glass = box(0,GW,0,GH,Z,1.1).edges("|Z").fillet(2.0)
for i,f in enumerate(frames):
    test(f, f'frame{i}/glass', glass); test(f, f'frame{i}/cover', cover)
    for n in ('backplate','boss','usbc plug 12.3x7.3','usbA plugs','eth'): test(f, f'frame{i}/{n}', hw[n])
    test(f, f'frame{i}/hdmi plugs', box(pi_x(39.2)-6.5,pi_x(25.8)+6.5,89.3,140,11.3,18.5))
    test(f, f'frame{i}/ribs', box(23.7,175.3,6.7,14.5,Z,9.4).union(box(23.7,175.3,104.5,112.4,Z,9.4)))
    test(f, f'frame{i}/studs', cq.Workplane("XY",origin=(0,0,Z)).pushPoints(CORNER).circle(2.1).extrude(STUD_Z-Z))
    x,y = CORNER[(0,2,3,1)[i]]
    sp = cq.Workplane("XY",origin=(x,y,TOP_Z)).circle(4).circle(2.6).extrude(SPACER)
    test(f, f'frame{i}/spacer', sp)
    up = f.val().intersect(sp.translate((0,0,-0.1)).val()).Volume()/0.1
    print(f'   spacer {i}: bears on {up:.0f} mm2, overlap cover/ribs', round(sp.val().intersect(cover.val()).Volume()+sp.val().intersect(hw['boss'].val()).Volume(),3))
for i in range(4):
    for k in range(i): test(frames[k], f'frame{k}/frame{i}', frames[i])
feet = [place(-SPAN/2), place(SPAN/2)]
for o in (False, True):
    for i,f in enumerate(feet):
        test(f, f"{'portrait' if o else 'landscape'} panel/foot{i}", seat(panel,o)); test(f, f"  cover/foot{i}", seat(cover,o)); test(f, f"  bezel/foot{i}", seat(bez,o))
        for k,fr in enumerate(frames): test(f, f'  frame{k}/foot{i}', seat(fr,o))
mf = 2*foot.val().Volume()*2.7e-6*9.81; cf = foot.val().Center().x
for n,H in (('landscape',GH),('portrait',GW)):
    cg, top, M = q(6,H/2+4)[0], q(0,H-4), (0.4+4*A.val().Volume()*2.7e-6+bez.val().Volume()*1.01e-6)*9.81   # 假设屏+Pi+罩 0.40 kg, 另加护角和前框
    arm = top[1]*math.cos(a)-(BASE-top[0])*math.sin(a)
    print(f"{n}: CG h={cg:.0f}/{BASE:.0f}, tip push at top = {(M*(BASE-cg)+mf*(BASE-cf))/arm:.1f} N")
bm = trimesh.load(OUT/'front-bezel-3dprint.stl'); c = trimesh.load(OUT/'pi-cover-3dprint.stl'); f = cq.importers.importStep(str(OUT/'foot-cnc-x2.step')); b=f.val().BoundingBox()
lim = [max(c.extents)<=100, c.volume/1000<=70, c.is_watertight, c.body_count==1, bm.is_watertight, bm.body_count==1, b.xlen<=80, b.ylen<=80, abs(b.zlen-8)<1e-6]
lim.append(clamp_ratio(f)>=0.4)
for n in ('corner-A-x2','corner-B-x2'):
    w=cq.importers.importStep(str(OUT/f'{n}.step')); fb=w.val().BoundingBox(); lim+=[fb.xlen<=80.001, fb.ylen<=80, abs(fb.zlen-8)<1e-6, w.solids().size()==1]
    slant=[x for x in w.faces().vals() if x.geomType()=='PLANE' and 0.01<abs(x.normalAt().z)<0.99]; v4=cq.importers.importStep(str(OUT.parent.parent/'v4'/'output'/f'{n}.step')); lim+=[abs(v4.val().Volume()-v4.val().intersect(w.val()).Volume())<1e-2 and abs(v4.val().Volume()-w.val().Volume())<1e-2]
    lim+=[not slant, clamp_ratio(w)>=0.4]
    print(n,round(fb.xlen,2),round(fb.ylen,2),round(fb.zlen,2),'vol',round(w.val().Volume()/1000,2))
# 前框比玻璃: 正面高出 -FRONT_Z, 侧面宽出 FG+FW; 0 = 侧边朝下, 90 = 正面朝下 (二维截面, 刚体)
C=0.6
for tilt in (0,30,60,80,90):
    r=math.radians(tilt); d=lambda out,z: out*math.cos(r)-z*math.sin(r)
    g=max(d(FG+FW,FRONT_Z+C),d(FG+FW-C,FRONT_Z)); bad+=g-d(0,0)<1; print(f'  drop tilt {tilt}: bezel ahead of glass by {g-d(0,0):.2f} mm')
print('3D size',c.extents.round(2),'vol',round(c.volume/1000,1),'| CNC',round(b.xlen,2),round(b.ylen,2),round(b.zlen,2),'| limits',lim)
side=[x for x in f.faces().vals() if x.geomType()=='PLANE' and 0.01<abs(x.normalAt().z)<0.99]
print('slanted CNC faces:',len(side),'| problems:',bad+lim.count(False))
