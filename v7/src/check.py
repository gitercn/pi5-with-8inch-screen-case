"""检查干涉、装配路径、支架配合和稳定性。用法: python check.py A 或 python check.py B"""
import math
from pathlib import Path
import cadquery as cq
import trimesh
from case import *

OUT=Path(__file__).resolve().parent.parent/"output"
V=sys.argv[1]
if V=='A': s=build_a(); bezel=None; WALL,FRONT=WALL_A,-RIM
else: (s,bezel),WALL,FRONT=build_b(),WALL_B,FRONT_B
solid=s.val()
Z=-20  # extend each part toward the screen: proves the case can drop on straight
parts={
 'glass':box(0,GW,0,GH,Z,1.1).edges('|Z').fillet(GR),'backplate':box(6.36,192.76,1.1,117.9,Z,7.4),
 'rib low':box(23.7,175.3,6.7,14.5,Z,9.4),'rib high':box(23.7,175.3,104.5,112.4,Z,9.4),
 'boss':box(141,193,19.6,99.4,Z,10.2),
 'pcb':box(54.5,139.5,31.5,87.5,Z,13.2),'sd':box(139.5,142.5,53,67,Z,12),
 'usb1':box(pi_x(88),pi_x(70),pi_y(47)-7.2,pi_y(47)+7.2,Z,29.3),
 'usb2':box(pi_x(88),pi_x(70),pi_y(29.1)-7.2,pi_y(29.1)+7.2,Z,29.3),
 'eth':box(pi_x(88),pi_x(67),pi_y(10.2)-8,pi_y(10.2)+8,Z,27),
 'usbc':box(pi_x(11.2)-4.6,pi_x(11.2)+4.6,80,88.8,Z,16.5),
 'hdmi0':box(pi_x(25.8)-3.8,pi_x(25.8)+3.8,80,89.2,Z,16.8),
 'hdmi1':box(pi_x(39.2)-3.8,pi_x(39.2)+3.8,80,89.2,Z,16.8),
 'gpio plug':box(125,139.5,31.5,38,Z,33.2),
 'dsi cable':box(84,150,73.3,86,Z,31),'power key':box(136,140.5,66.8,71.4,Z,16),
 'dsi conn':box(145.6,152,67.8,87.5,Z,13),'pwr conn':box(145.6,151.4,34.1,42.7,Z,16),
}
for i,(x,y) in enumerate(CORNER): parts[f'stud{i}']=cq.Workplane("XY",origin=(x,y,Z)).circle(2.1).extrude(STUD_Z-Z)
plugs={
 'usbA low plug':box(12,51.5,pi_y(47)-8,pi_y(47)+8,13,22),
 'usbA low plug2':box(12,51.5,pi_y(29.1)-8,pi_y(29.1)+8,13,22),
 'rj45 plug':box(12,51.5,pi_y(10.2)-7,pi_y(10.2)+7,13,26),
 'usbc plug 12.3x7.3':box(pi_x(11.2)-6.15,pi_x(11.2)+6.15,89,140,10.95,18.25),
 'hdmi plug 11x7':box(pi_x(25.8)-5.5,pi_x(25.8)+5.5,89.3,140,11.5,18.5),
 'hdmi plug2 11x7':box(pi_x(39.2)-5.5,pi_x(39.2)+5.5,89.3,140,11.5,18.5)}
access={
 'sd card pulled out':box(139.5,158,53.9,65.1,10.3,11.3),
 'finger to sd 16mm':box(142,165.5,51.5,67.5,11.6,60),
 'finger to key 12mm':box(141.6,175,63.1,75.1,14.3,26)}
bad=0
def test(solid,n,p):
    global bad
    c=solid.intersect(p.val()).Volume(); bad+=c>1e-3
    print(f"{'BAD' if c>1e-3 else 'ok '} {n:20} overlap={c:.3f} gap={solid.distance(p.val()):.2f}")
for g in (parts,plugs,access):
    for n,p in g.items(): test(solid,n,p)

if bezel:
    # 前框从正面装上: 障碍物向后延伸
    bz=bezel.val()
    for n,p in {'glass':box(0,GW,0,GH,0,30).edges('|Z').fillet(GR),'backplate':box(6.36,192.76,1.1,117.9,1.1,30),
                'active area':box(10.59,183.41,5.38,113.62,-20,0),'B case':s}.items(): test(bz,'bezel/'+n,p)
    tip=TRAY_TOP-CB_H-SCREW_L
    print('screw bite',round(SPLIT-tip,2),'room below tip',round(tip-(SPLIT-PILOT_DEEP),2),'front skin',round(SPLIT-PILOT_DEEP-FRONT,2),'under head',round(TRAY_TOP-CB_H-SPLIT,2))
    bad+= SPLIT-tip<4 or tip-(SPLIT-PILOT_DEEP)<1
    for x,y in SCREWS:
        cyl=lambda r,z0,z1: cq.Workplane("XY",origin=(x,y,z0)).circle(r).extrude(z1-z0)
        w=cyl(1.49,SPLIT,TRAY_TOP-CB_H).union(cyl(2.5,TRAY_TOP-CB_H,TRAY_TOP-0.4)).union(cyl(1.04,tip,SPLIT))
        for n,o in (('case',s),('bezel',bezel),('usbc',plugs['usbc plug 12.3x7.3']),('hdmi',plugs['hdmi plug2 11x7'])):
            c=w.val().intersect(o.val()).Volume(); bad+=c>1e-3
            if c>1e-3: print('BAD screw',x,y,n,c)
        # 孔壁: 把孔加大后仍应完全在实体内
        for n,o,r,z0,z1 in (('head',s,CB_D/2+1,TRAY_TOP-CB_H+.1,TRAY_TOP-1.1),('shank',s,CLEAR/2+1,SPLIT+.1,11),('pilot',bezel,PILOT/2+1.5,SPLIT-PILOT_DEEP+.1,SPLIT-.1)):
            k=cyl(r,z0,z1); hole={'head':CB_D,'shank':CLEAR,'pilot':PILOT}[n]/2
            miss=k.cut(cyl(hole+.01,z0-1,z1+1)).val().cut(o.val()).Volume(); bad+=miss>1e-2
            if miss>1e-2: print('BAD thin wall at',x,y,n,round(miss,2))
# 正面朝下 / 侧着落到平面时, 外框是否先于玻璃着地
for tilt in (0,30,60,80,90):
    r=math.radians(tilt); d=lambda o,z: o*math.cos(r)-z*math.sin(r); m0=GAP+WALL
    g=max(d(m0,FRONT+.6),d(m0-.6,FRONT)); bad+=g<1; print(f'  drop tilt {tilt}: frame ahead of glass by {g:.2f}')

st,q=build_stand()
m=GAP+WALL
# case -> stand: s=along the table (width), t=up the screen, n=screen normal (= case z)
heads=cq.Workplane("XY",origin=(0,0,TRAY_TOP)).pushPoints(CORNER).circle(2.5).extrude(2.2)
full=s.union(heads)
if bezel: full=full.union(bezel)
land=full.translate((-97,m,0))                              # y=0 edge down
port=full.rotate((0,0,0),(0,0,1),-90).translate((-59.5,GW+m,0)) # x=194 edge down
def seat(w):
    # local (x,t,n) -> world (x,h,v)
    a=math.radians(TILT)
    pl=cq.Plane(origin=(STAND_W/2,)+q(0.3-FRONT,0.02),xDir=(-1,0,0),normal=(0,math.cos(a),-math.sin(a)))
    return cq.Workplane(obj=w.val().moved(pl.location))
asm={}
for n,w in (('landscape',land),('portrait',port)):
    asm[n]=seat(w); test(st.val(),'stand '+n,asm[n])
    b=asm[n].val().BoundingBox(); print('   lowest point above table',round(b.zmin,2),'height',round(b.zmax,1),'depth',round(b.ymin,1),round(b.ymax,1))
a=math.radians(TILT)
for n,half,H in (('landscape',GH/2+m,GH+2*m),('portrait',GW/2+m,GW+2*m)):
    cg=q(9,half)[0]; top=q(0,H-8)
    M=0.45*9.81   # assumed: screen+Pi+case 0.45 kg
    # push at top of glass, normal to screen; tipping about rear edge of the base (h=STAND_D,v=0)
    arm=(top[1])*math.cos(a)-(STAND_D-top[0])*math.sin(a)
    print(f'{n}: CG at h={cg:.0f} of base 0..{STAND_D:.0f}; push at top edge to tip = {M*(STAND_D-cg)/arm:.1f} N')
for n in (['A-case'] if V=='A' else ['B-case','B-bezel'])+['stand']:
    k=trimesh.load(OUT/f'{n}.stl'); r=cq.importers.importStep(str(OUT/f'{n}.step'))
    bad+= not(k.is_watertight and k.body_count==1 and r.solids().size()==1)
    print(n,'STL watertight',k.is_watertight,'bodies',k.body_count,'vol',round(k.volume/1000,1),'| STEP solids',r.solids().size(),'vol',round(r.val().Volume()/1000,1))
print(V,'problems:',bad)
