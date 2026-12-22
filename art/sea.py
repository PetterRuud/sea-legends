"""Renders the open sea for the button that leads there: /Applications/Blender.app/Contents/MacOS/Blender -b -P art/sea.py -- <picture.png>"""
import bpy, sys
from mathutils import Vector

WATER, FOAM = (0.004, 0.045, 0.13), (0.75, 0.85, 0.9)
SKY = [(0.0, (0.5, 0.72, 0.92)), (0.12, (0.25, 0.5, 0.85)), (0.5, (0.05, 0.2, 0.6))]  # from the horizon up


def ramp(n, colours):
    r = n.new("ShaderNodeValToRGB")
    while len(r.color_ramp.elements) < len(colours):
        r.color_ramp.elements.new(0.5)
    for e, (at, c) in zip(r.color_ramp.elements, colours):
        e.position, e.color = at, (*c, 1)
    return r


def add(name, data, at=(0, 0, 0), towards=None):
    o = bpy.data.objects.new(name, data)
    o.location = at
    if towards is not None:
        o.rotation_euler = Vector(towards).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return o


bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene

mesh = bpy.data.meshes.new("sea")
q = add("sea", mesh, (-30, -10, 0)).modifiers.new("sea", "OCEAN")
q.resolution = q.viewport_resolution = 14
q.spatial_size, q.size, q.repeat_x, q.repeat_y = 30, 1, 3, 3
q.wave_scale, q.choppiness, q.wind_velocity, q.time = 0.75, 1.2, 9, 3.2
q.use_normals, q.use_foam, q.foam_coverage, q.foam_layer_name = False, True, 0.05, "foam"
m = bpy.data.materials.new("water")
m.use_nodes = True
n, l = m.node_tree.nodes, m.node_tree.links
foam, r, p = n.new("ShaderNodeVertexColor"), ramp(n, [(0.05, WATER), (0.5, FOAM)]), n["Principled BSDF"]
foam.layer_name = "foam"
l.new(foam.outputs[0], r.inputs[0])
l.new(r.outputs[0], p.inputs["Base Color"])
p.inputs["Roughness"].default_value = 0.12
mesh.materials.append(m)

w = bpy.data.worlds.new("sky")
w.use_nodes = True
s.world = w
n, l = w.node_tree.nodes, w.node_tree.links
t, z, sky = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), ramp(n, SKY)
l.new(t.outputs["Generated"], z.inputs[0])
l.new(z.outputs[2], sky.inputs[0])
flat, x, clouds, mix = n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise"), ramp(n, [(0.5, (0, 0, 0)), (0.72, (1, 1, 1))]), n.new("ShaderNodeMix")
flat.inputs["Scale"].default_value = (3, 3, 14)
x.inputs["Detail"].default_value = 9
mix.data_type = "RGBA"
mix.inputs[7].default_value = (1, 1, 1, 1)
l.new(t.outputs["Generated"], flat.inputs[0])
l.new(flat.outputs[0], x.inputs["Vector"])
l.new(x.outputs[0], clouds.inputs[0])
l.new(clouds.outputs[0], mix.inputs["Factor"])
l.new(sky.outputs[0], mix.inputs[6])
l.new(mix.outputs[2], n["Background"].inputs[0])
n["Background"].inputs[1].default_value = 0.9

sun = bpy.data.lights.new("sun", "SUN")
sun.energy, sun.angle, sun.color = 4, 0.03, (1, 0.9, 0.75)
add("sun", sun, towards=(0.5, 0.6, -0.8))
camera = bpy.data.cameras.new("camera")
camera.lens = 50
s.camera = add("camera", camera, (0, -9, 1.5), (0, 9, -0.35))
s.render.engine = "CYCLES"
s.cycles.samples, s.cycles.use_denoising = 96, True
s.render.resolution_x = s.render.resolution_y = 400
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - High Contrast"
s.render.filepath = sys.argv[sys.argv.index("--") + 1]
bpy.ops.render.render(write_still=True)
