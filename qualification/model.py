"""In-memory R4.2 campaign.py model builder and schedule. No evidence writers."""
import math
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from simulation.source import SOURCE
from simulation.controller import stations, unit

SRC = SOURCE / "robotstudio_so101"
def si(x):
    return ' '.join(f'{v/1000:.10g}' for v in x)

def build(mass,mu,od=32,output_xy=(0,0),response=1.0):
    root = ET.parse(SRC/'so101.xml').getroot()
    root.find('compiler').set('meshdir','../robotstudio_so101/assets')
    root.find('option').attrib.update(timestep='0.002',iterations='40',impratio='30')
    world = root.find('worldbody')
    tool = world.find(".//body[@name='gripper']")
    for child in list(tool):
        if child.tag not in ('joint','inertial'):
            tool.remove(child)
    def geom(parent,name,p,size,kind='box',yaw=0,**kw):
        ET.SubElement(parent,'geom',name=name,type=kind,pos=si(p),size=si(size),
                      euler=f'0 0 {yaw}',**kw)
    geom(tool,'housing',[0,0,-8],[29,12,8])
    geom(tool,'cable',[0,22,-12],[8],'sphere')
    act = root.find('actuator')
    act.remove(act[-1])
    for side,s in [('left',-1),('right',1)]:
        b=ET.SubElement(tool,'body',name=side)
        ET.SubElement(b,'joint',name=side,type='slide',axis=f'{s} 0 0',range='.012 .026',
                      damping='2',armature='.005',frictionloss='0')
        ET.SubElement(act,'position',name=side,joint=side,kp='1500',kv='9',
                      ctrlrange='.012 .026',forcerange='-4 4')
        geom(b,side+'Stem',[s*3,0,-30],[2,4,16],mass='.009')
        geom(b,side+'Rail',[s*3,-16,-48],[2,18,4],mass='.005')
        geom(b,side+'Pad',[s,-29,-48],[1,8,7],mass='.002',priority='2',
             solref='.005 1',friction=f'{mu} .002 .0002',condim='6')
    geom(world,'deck',[150,0,-9],[460,380,9])
    for i,(x,y,z,a,b,c) in enumerate([
        (150,0,652,464,384,2),(-312,0,325,2,380,325),(612,0,325,2,380,325),
        (150,-382,325,460,2,325),(150,382,325,460,2,325)]):
        geom(world,'guard'+str(i),[x,y,z],[a,b,c])
    geom(world,'camera',[150,0,600],[25,25,15])
    geom(world,'pump',[410,-80,75],[60,60,75])
    geom(world,'floorA',[280,-7.5,1],[210,62.5,1])
    geom(world,'floorB',[252.5,-150,1],[237.5,80,1])
    poly=[(15,-230),(490,-230),(490,55),(70,55),(70,-70),(15,-70),(15,-230)]
    for i,((x,y),(u,v)) in enumerate(zip(poly,poly[1:])):
        geom(world,'lip'+str(i),[(x+u)/2,(y+v)/2,4],[max(1,abs(x-u)/2),max(1,abs(y-v)/2),4])
    for k,p in stations.items():
        a=math.atan2(*unit[k][::-1])
        if k=='W':
            geom(world,k,[*p,27],[27,3],'cylinder')
            geom(world,'bar',[*(p+30*unit[k]),13.5],[40,6.35,6.35],yaw=a)
            geom(world,'boss',[*p,21.925],[5,2.075],'cylinder')
        else:
            h=30 if k=='D' else 27.5
            geom(world,k,[*p,16],[h,h,14])
            for i in range(16):
                t=i*math.pi/8
                geom(world,k+str(i),[*(p+21*np.array([math.cos(t),math.sin(t)])),31],[2,4.6,1],yaw=t)
    tip=stations['D']+5*unit['D']
    geom(world,'tip',[*tip,94],[3,9],'cylinder')
    geom(world,'tube',[*(tip+60*unit['D']),103],[61,3,3],yaw=math.atan2(*unit['D'][::-1]))
    geom(world,'post',[*(tip+120*unit['D']),52.5],[5,5,50.5])
    cup=ET.SubElement(world,'body',name='cup',pos=si([208,10,50.05]))
    ET.SubElement(cup,'freejoint')
    geom(cup,'bottom',[0,0,-19],[od/2,1],'cylinder',mass=str(mass*.00025),solref='.005 1')
    for i in range(16):
        t=i*math.pi/8
        geom(cup,'wall'+str(i),[(od/2-1)*math.cos(t),(od/2-1)*math.sin(t),1],[1,od*.0984375,19],yaw=t,
             mass=str(mass*.00075/16),solref='.005 1')
    ET.indent(root)
    for g in world.findall("geom"):
        if g.get("name").startswith("O"):
            xyz = np.fromstring(g.get("pos"), sep=" ")
            xyz[:2] += np.asarray(output_xy)/1000
            g.set("pos", " ".join(map(str, xyz)))
    root.find("compiler").set("meshdir",str(SRC/"assets"))
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    model.actuator_gainprm[:,0] *= response
    model.actuator_biasprm[:,1] *= response
    return model

def schedule():
    for i in range(1,101):
        yield i,'nominal',15,.8,0,0,i,32,0,True
    # Balanced factorial including both directions and end points.
    from itertools import product
    for i,(g,mu,pan,lag,od,bias) in enumerate(product(
            [10,30],[.3,.8],[-12,12],[0,10],[31.5,32.5],[-.15,.15]),101):
        yield i,'operating',g,mu,pan,lag,i,od,bias,True
    for i,pan in enumerate([-12,12,-12,12],165):
        yield i,'control' if i<167 else 'paired',15,.8,pan,0,1,32,0,i>=167
    for i,(mu,pan,lag,bias) in enumerate([
            (.05,-12,30,0),(.1,12,30,0),(.2,-12,30,0),(.3,12,30,0),
            (.8,12,0,-3),(.8,-12,0,3)],169):
        yield i,'stress',30,mu,pan,lag,1,32,bias,True

    # ID >=28 at constant 2 mm wall. Repeat lower OD cases at OD32.
    for i,(g,mu,pan,lag,bias) in enumerate(product(
            [10,30],[.3,.8],[-12,12],[0,10],[-.15,.15]),175):
        seed=101+4*((i-175)//2)+(i-175)%2
        yield i,"id_check",g,mu,pan,lag,seed,32,bias,True
