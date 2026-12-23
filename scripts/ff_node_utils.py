import bpy, math
from mathutils import Vector

def norm4(c):
    return (float(c[0]),float(c[1]),float(c[2]),1.0)

def new_group(name):
    ng=bpy.data.node_groups.get(name)
    if ng: bpy.data.node_groups.remove(ng)
    ng=bpy.data.node_groups.new(name,'ShaderNodeTree')
    ng.use_fake_user=True
    return ng

def sock(ng,name,inout,stype,default=None):
    s=ng.interface.new_socket(name=name,in_out=inout,socket_type=stype)
    if default is not None:
        if stype=='NodeSocketColor': default=norm4(default)
        s.default_value=default
    return s

def N(ng,typ,name=None,loc=(0,0),**props):
    n=ng.nodes.new(typ); n.location=loc
    if name: n.name=name; n.label=name
    for k,v in props.items(): setattr(n,k,v)
    return n

def link(ng,a,b):
    ng.links.new(a,b)

def set_in(ng,inp,v):
    if hasattr(v,'is_output'): ng.links.new(v,inp)
    else:
        if hasattr(inp,'default_value'):
            try: inp.default_value=v
            except Exception:
                try: inp.default_value=norm4(v)
                except Exception: pass

def math(ng,op,a,b=None,c=None,loc=(0,0),name=None,clamp=False):
    n=N(ng,'ShaderNodeMath',name,loc,operation=op); n.use_clamp=clamp
    set_in(ng,n.inputs[0],a)
    if b is not None: set_in(ng,n.inputs[1],b)
    if c is not None: set_in(ng,n.inputs[2],c)
    return n.outputs[0]

def vmath(ng,op,a,b=None,scale=None,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeVectorMath',name,loc,operation=op)
    set_in(ng,n.inputs[0],a)
    if b is not None: set_in(ng,n.inputs[1],b)
    if scale is not None: set_in(ng,n.inputs[3],scale)
    if op in ('DOT_PRODUCT','LENGTH','DISTANCE'): return n.outputs[1]
    return n.outputs[0]

def smooth(ng,value,lo,hi,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeMapRange',name,loc,interpolation_type='SMOOTHSTEP',clamp=True)
    set_in(ng,n.inputs[0],value); set_in(ng,n.inputs[1],lo); set_in(ng,n.inputs[2],hi)
    n.inputs[3].default_value=0.0; n.inputs[4].default_value=1.0
    return n.outputs[0]

def clamp01(ng,value,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeClamp',name,loc); n.clamp_type='MINMAX'
    set_in(ng,n.inputs['Value'],value); n.inputs['Min'].default_value=0.0; n.inputs['Max'].default_value=1.0
    return n.outputs[0]

def mixrgb(ng,blend,fac,c1,c2,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeMixRGB',name,loc,blend_type=blend)
    set_in(ng,n.inputs[0],fac); set_in(ng,n.inputs[1],c1); set_in(ng,n.inputs[2],c2)
    return n.outputs[0]

def col3(ng,r,g,b,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeCombineColor',name,loc,mode='RGB')
    for i,v in enumerate([r,g,b]): set_in(ng,n.inputs[i],v)
    return n.outputs[0]

def tex(ng,image,name,loc=(0,0),vector=None,extension='REPEAT',interp='Linear',projection='FLAT'):
    n=N(ng,'ShaderNodeTexImage',name,loc)
    n.image=image; n.extension=extension; n.interpolation=interp; n.projection=projection
    if vector is not None: set_in(ng,n.inputs['Vector'],vector)
    return n

def combine_xyz(ng,x,y,z,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeCombineXYZ',name,loc)
    for i,v in enumerate([x,y,z]): set_in(ng,n.inputs[i],v)
    return n.outputs[0]

def separate_rgb(ng,color,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeSeparateColor',name,loc,mode='RGB'); set_in(ng,n.inputs[0],color)
    return n.outputs

def value(ng,val,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeValue',name,loc); n.outputs[0].default_value=float(val)
    return n.outputs[0]

def rgb_node(ng,color,loc=(0,0),name=None):
    n=N(ng,'ShaderNodeRGB',name,loc); n.outputs[0].default_value=norm4(color); return n.outputs[0]

def add_shader_output(mat):
    nt=mat.node_tree; out=N(nt,'ShaderNodeOutputMaterial','Material Output',(520,0)); return out
