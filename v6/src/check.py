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
P = build_frame(); names=[n for n in P]+[n+"'" for n in P]
frames = list(P.values())+[mate(p) for p in P.values()]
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
def seat(w, port):
    w = w.rotate((0,0,0),(0,0,1),-90).translate((-GH/2,GW,0)) if port else w.translate((-GW/2,0,0))
    return cq.Workplane(obj=w.val().moved(pl.location))
# foot plane (h,v) -> world (y,z), extruded along x
def place(xc): return cq.Workplane(obj=(build_foot(True) if xc<0 else foot).val().moved(cq.Plane(origin=(xc-FT/2,0,0),xDir=(0,1,0),normal=(1,0,0)).location))
glass = box(0,GW,0,GH,Z,1.1).edges("|Z").fillet(2.0)
# 前层从正面套上: 障碍物向后延伸; 后层从背面盖上: 障碍物向前延伸
def sweep(front):
    a = lambda z0,z1: (z0,30) if front else (Z,z1)
    return {'glass': box(0,GW,0,GH,*a(0,1.1)).edges("|Z").fillet(2.0), 'backplate': box(6.36,192.76,1.1,117.9,*a(1.1,7.4)),
            'boss': box(141,193,19.6,99.4,*a(7.4,10.2)),
            'ribs': box(23.7,175.3,6.7,14.5,*a(7.4,9.4)).union(box(23.7,175.3,104.5,112.4,*a(7.4,9.4))),
            'studs': cq.Workplane("XY",origin=(0,0,a(7.4,STUD_Z)[0])).pushPoints(CORNER).circle(2.1).extrude(a(7.4,STUD_Z)[1]-a(7.4,STUD_Z)[0])}
fixed = {'cover':cover, 'usbc plug':hw['usbc plug 12.3x7.3'], 'usbA plugs':hw['usbA plugs'], 'eth':hw['eth'],
         'hdmi plugs':box(pi_x(39.2)-6.5,pi_x(25.8)+6.5,89.3,140,11.3,18.5), 'active area':box(10.59,183.41,5.38,113.62,-20,0)}
sw = {True:sweep(True), False:sweep(False)}
for nm,f in zip(names,frames):
    for n,o in {**sw[nm.startswith('front')], **fixed}.items(): test(f, f'{nm}/{n}', o)
for i in range(16):
    for k in range(i): test(frames[k], f'frame{k}/frame{i}', frames[i])
def cyl(x,y,r,z0,z1): return cq.Workplane("XY",origin=(x,y,z0)).circle(r).extrude(z1-z0)
# 垫圈: 压在后层护角上, 不碰其他东西
for x,y in CORNER:
    w = cyl(x,y,5,TOP_Z,TOP_Z+WASHER).cut(cyl(x,y,2.65,TOP_Z,TOP_Z+WASHER))
    up = sum(f.val().intersect(w.translate((0,0,-0.1)).val()).Volume() for f in frames)/0.1; bad += up<25
    for n,o in (('cover',cover),('boss',hw['boss'])): test(w, f'washer/{n}', o)
    print(f'washer bears on {up:.0f} mm2; clamp preload {TOP_Z-WEB_Z+WASHER-(STUD_Z-7.4):.2f} mm')
# 螺丝: M2.5x8, 背面超薄头 (直径 5, 厚 0.8), 拧进前层盲孔; 前层内的螺杆按底孔直径检查
tip = TOP_Z-SCREW_L; engage = MID_Z-tip; room = tip-(MID_Z-TAP_DEEP); bad += engage<4 or room<1.5; screws=[]
print('thread engagement',round(engage,2),'room below tip',round(room,2),'front skin',round(MID_Z-TAP_DEEP-FRONT_Z,2),'head top z',round(TOP_Z+0.8,2))
print('screws', len(SCREWS), 'tip z', round(tip,2))
link={}
for x,y in SCREWS:
    s = cyl(x,y,TAP_D/2-0.01,tip,MID_Z).union(cyl(x,y,1.25,MID_Z,TOP_Z)).union(cyl(x,y,2.5,TOP_Z,TOP_Z+0.8)); screws.append(s)
    for n,f in zip(names,frames): 
        c=f.val().intersect(s.val()).Volume(); bad += c>1e-3
        if c>1e-3: print('BAD screw',x,y,n,c)
    for n in ('cover','usbc plug 12.3x7.3','hdmi plugs','usbA plugs'):
        o = cover if n=='cover' else box(pi_x(39.2)-6.5,pi_x(25.8)+6.5,89.3,140,11.3,18.5) if n=='hdmi plugs' else hw[n]
        test(s, f'screw {x:.0f},{y:.0f}/{n}', o)
    gone = lambda f: cyl(x,y,2.2,-20,20).val().intersect(f.val()).Volume()>5
    hit=[n for n,f in zip(names,frames) if gone(f)]
    if len(hit)!=2 or hit[0][0]==hit[1][0]: bad+=1; print('BAD screw joins',x,y,hit)
    for n in hit: link.setdefault(n,[]).append(hit)
for n in names:
    k=len(link.get(n,[])); bad += k<2
    if "'" not in n: print(f'  {n}: {k} screws, joins', sorted({m for h in link[n] for m in h if m!=n}))
seen={names[0]}
while True:
    new={m for n in seen for h in link[n] for m in h}-seen
    if not new: break
    seen|=new
bad += len(seen)!=16; print('ring connected:', len(seen),'of 16')
# 每件两端到最近螺丝的悬空长度, 以及相邻螺丝的最大间距
for n,f in zip(names,frames):
    b=f.val().BoundingBox()
    for ax,lo,hi,on in ((0,b.xmin,b.xmax,lambda p: min(abs(p[1]-SC),abs(p[1]-GH+SC))<1.5 and b.ymin<p[1]<b.ymax),
                        (1,b.ymin,b.ymax,lambda p: min(abs(p[0]-SC),abs(p[0]-GW+SC))<1.5 and b.xmin<p[0]<b.xmax)):
        if hi-lo<30: continue
        t=sorted({p[ax] for p in SCREWS if on(p) and lo<p[ax]<hi})
        end=max(t[0]-lo,hi-t[-1]); mid=max([v-u for u,v in zip(t,t[1:])]+[0]); bad+= end>13 or mid>35
        if "'" not in n: print(f"  {n} {'xy'[ax]}: overhang {end:.1f}, max pitch {mid:.1f}")
feet = [place(-SPAN/2), place(SPAN/2)]
# 支架: 铜柱和螺丝头
posts = [cq.Workplane("YZ",origin=(-POST_L/2,0,0)).center(h,v).polygon(6,8.1).extrude(POST_L) for h,v in RODS]
bad += CB_H<2.2+0.3
print('foot: wall under head',round(FT-CB_H,2),'head below surface',round(CB_H-2.2,2),'post bottom above table',round(min(v for _,v in RODS)-4.05,2))
for o in (False,True):
    for k,p in enumerate(posts):
        test(p, f'post{k}/panel', seat(panel,o)); test(p, f'post{k}/cover', seat(cover,o))
        for n,fr in zip(names,frames): test(p, f'post{k}/{n}', seat(fr,o))
for o in (False, True):
    for i,f in enumerate(feet):
        test(f, f"{'portrait' if o else 'landscape'} panel/foot{i}", seat(panel,o)); test(f, f"  cover/foot{i}", seat(cover,o))
        for k,fr in enumerate(frames): test(f, f'  frame{k}/foot{i}', seat(fr,o))
        for k,fr in enumerate(screws): test(f, f'  screw{k}/foot{i}', seat(fr,o))
mf = 2*foot.val().Volume()*2.7e-6*9.81; cf = foot.val().Center().x
for n,H in (('landscape',GH),('portrait',GW)):
    cg, top, M = q(6,H/2+4)[0], q(0,H-4), (0.4+sum(f.val().Volume() for f in frames)*2.7e-6)*9.81   # 假设屏+Pi+罩 0.40 kg, 另加外框
    arm = top[1]*math.cos(a)-(BASE-top[0])*math.sin(a)
    print(f"{n}: CG h={cg:.0f}/{BASE:.0f}, tip push at top = {(M*(BASE-cg)+mf*(BASE-cf))/arm:.1f} N")
c = trimesh.load(OUT/'pi-cover-3dprint.stl'); f = cq.importers.importStep(str(OUT/'foot-R-x1.step')); b=f.val().BoundingBox()
lim = [max(c.extents)<=100, c.volume/1000<=70, c.is_watertight, c.body_count==1, b.xlen<=80, b.ylen<=80, abs(b.zlen-FT)<1e-6]
lim.append(clamp_ratio(f)>=0.4)
fl=cq.importers.importStep(str(OUT/'foot-L-x1.step')); lim+=[clamp_ratio(fl)>=0.4, max(fl.val().BoundingBox().xlen,fl.val().BoundingBox().ylen)<=80, fl.solids().size()==1]
def min_wall(part):
    """每个圆孔到其他竖直面的最小距离"""
    fs=[x for x in part.val().Faces() if x.geomType()!='PLANE' or abs(x.normalAt().z)<.01]; m=99
    for h in fs:
        b=h.BoundingBox()
        if h.geomType()!='CYLINDER' or min(abs(b.xlen-d)+abs(b.ylen-d) for d in (TAP_D,SCREW_D,ROD_D,CB_D))>.02: continue
        hc=h.Center()
        for o in fs:
            oc=o.Center()
            if o is h or abs(oc.x-hc.x)+abs(oc.y-hc.y)<1e-3: continue
            m=min(m,h.distance(o))
    return m
print('foot L/R clamp',round(clamp_ratio(fl),3),round(clamp_ratio(f),3),'min hole wall',round(min_wall(f),2),round(min_wall(fl),2)); lim+=[min_wall(f)>=1.5,min_wall(fl)>=1.5]
for n in P:
    w=cq.importers.importStep(str(OUT/f'{n}-x2.step')); fb=w.val().BoundingBox(); r=clamp_ratio(w)
    slant=[x for x in w.faces().vals() if x.geomType()=='PLANE' and 0.01<abs(x.normalAt().z)<0.99]
    lim+=[fb.xlen<=80.001, fb.ylen<=80.001, 2<=fb.zlen<=8.001, w.solids().size()==1, not slant, r>=0.4, min_wall(w)>=1.45]
    print(f'{n:15} {fb.xlen:.1f} x {fb.ylen:.1f} x {fb.zlen:.1f}  clamp {r:.0%}  {w.val().Volume()*2.7e-3:.0f} g  hole wall {min_wall(w):.2f}')
bb=cq.Workplane(obj=cq.Compound.makeCompound([f.val() for f in frames])).val().BoundingBox(); print('frame',round(bb.xlen,1),round(bb.ylen,1),round(bb.zlen,1),'mass g',round(sum(f.val().Volume() for f in frames)*2.7e-3))
# 外框比玻璃: 正面高出 -FRONT_Z, 侧面宽出 FG+FW; 0 = 侧边朝下, 90 = 正面朝下 (二维截面, 刚体)
C=0.2
for tilt in (0,30,60,80,90):
    r=math.radians(tilt); d=lambda out,z: out*math.cos(r)-z*math.sin(r)
    g=max(d(FG+FW,FRONT_Z+C),d(FG+FW-C,FRONT_Z)); bad+=g-d(0,0)<1; print(f'  drop tilt {tilt}: bezel ahead of glass by {g-d(0,0):.2f} mm')
# 热胀冷缩: 铝 23.6e-6, 钠钙玻璃 9e-6, 钢背板 12e-6 (材料系数为通用值)
for dT in (-30, 40):
    g=(23.6e-6-9e-6)*GW*dT/2; st=(23.6e-6-12e-6)*170*dT/2; sm=23.6e-6*80*dT
    print(f'  dT {dT:+}: gap to glass {FG:.1f} -> {FG+g:.2f} per side, stud shift {st:+.3f}, seam change if pieces are free {-sm:+.3f}')
    bad += FG+g<0.3
print('3D size',c.extents.round(2),'vol',round(c.volume/1000,1),'| CNC',round(b.xlen,2),round(b.ylen,2),round(b.zlen,2),'| limits',lim)
side=[x for x in f.faces().vals() if x.geomType()=='PLANE' and 0.01<abs(x.normalAt().z)<0.99]
print('slanted CNC faces:',len(side),'| problems:',bad+lim.count(False))
