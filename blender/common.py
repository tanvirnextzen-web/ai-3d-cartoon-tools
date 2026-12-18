"""common.py — shared Blender helpers for the 3D পুচুর উল্টা বুঝ pipeline.

Scene setup (Eevee, 720x1280 @ 24fps), cartoon toon materials with ink outlines,
camera, sun + fill lights, ground with contact shadow, and small mesh builders
used by the character modules.

Runs inside Blender's Python (bpy), tested on Blender 4.5 LTS. No network
access, no telemetry. Run headless, e.g.:

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/common.py -- --out renders/test_frame.png

which renders one empty-scene test frame (acceptance test for plan step 1.2).
"""
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Vector

FPS = 24
VERTICAL = (720, 1280)    # Facebook Reel
LANDSCAPE = (1280, 720)   # YouTube cut

INK = '#2a1a1f'           # outline colour used by the 2D model sheets


def _pick_style():
    """'soft' (smooth, feature-film style: soft light, sheen fur, glossy eyes, no
    outline, textures, colour grade; the default for new work since 2026-12-17,
    UPGRADE-SOFT.md) or 'toon' (cel bands + ink outline, kept as an option).
    Chosen by `-- --style toon` on the Blender command line or CARTOON_STYLE=toon."""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    st = a[a.index('--style') + 1] if '--style' in a and a.index('--style') + 1 < len(a) else None
    st = (st or os.environ.get('CARTOON_STYLE') or 'soft').strip().lower()
    return st if st in ('toon', 'soft') else 'soft'


STYLE = _pick_style()


def _pick_quality():
    """Render-speed preset: 'draft' (fast previews / speed probes), 'normal' (default,
    episode quality) or 'final' (stills for approval sheets, thumbnails).
    `-- --quality draft` on the Blender command line or CARTOON_QUALITY=draft."""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    q = a[a.index('--quality') + 1] if '--quality' in a and a.index('--quality') + 1 < len(a) else None
    q = (q or os.environ.get('CARTOON_QUALITY') or 'normal').strip().lower()
    return q if q in ('draft', 'normal', 'final') else 'normal'


QUALITY = _pick_quality()
# per preset: sample cap/floor, max resolution %, screen-trace + GI resolution divisor,
# shadow map scale, soft-shadow rays/steps, GI steps
_Q = {
    'draft':  dict(max_samples=6, min_samples=1, max_percent=50, trace='2', gi='4', shadow=0.5,
                   rays=1, steps=4, gi_steps=4, density=0.35),
    'normal': dict(max_samples=64, min_samples=1, max_percent=100, trace='2', gi='2', shadow=1.0,
                   rays=2, steps=6, gi_steps=6, density=1.0),
    'final':  dict(max_samples=128, min_samples=32, max_percent=100, trace='1', gi='1', shadow=1.0,
                   rays=3, steps=8, gi_steps=8, density=1.0),
}[QUALITY]
# ground-cover scatter (grass, flowers, pebbles) multiplier; CARTOON_DENSITY overrides it
try:
    DENSITY = max(0.0, float(os.environ.get('CARTOON_DENSITY', _Q['density'])))
except ValueError:
    DENSITY = _Q['density']


def _set_inputs(node, **values):
    """Set node inputs by name; silently skip names this Blender version lacks."""
    for key, val in values.items():
        sock = node.inputs.get(key.replace('_', ' '))
        if sock is not None:
            sock.default_value = val


def _set_attrs(obj, **values):
    for key, val in values.items():
        if hasattr(obj, key):
            try:
                setattr(obj, key, val)
            except (TypeError, ValueError):
                pass


# --------------------------------------------------------------------------
# CLI / colour helpers
# --------------------------------------------------------------------------
def script_args(argv=None):
    """Arguments after the '--' separator on Blender's command line."""
    argv = sys.argv if argv is None else argv
    return argv[argv.index('--') + 1:] if '--' in argv else []


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(hex_color, alpha=1.0):
    """'#f7a94b' -> linear RGBA tuple for Blender colour sockets."""
    h = hex_color.lstrip('#')
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (alpha,)


# --------------------------------------------------------------------------
# Scene / render
# --------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(width=VERTICAL[0], height=VERTICAL[1], fps=FPS, samples=16, percent=100):
    """Eevee, PNG output, tuned by the QUALITY preset (draft / normal / final):
    sample count and resolution are clamped by the preset; soft-style ray tracing and
    GI run at half resolution (denoised) except for 'final' stills."""
    q = _Q
    samples = max(q['min_samples'], min(q['max_samples'], int(samples)))
    percent = min(q['max_percent'], int(percent))
    scene = bpy.context.scene
    r = scene.render
    try:
        r.engine = 'BLENDER_EEVEE_NEXT'   # Blender 4.2 – 4.5
    except TypeError:
        r.engine = 'BLENDER_EEVEE'        # Blender 5.x renamed it back
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, percent
    r.fps, r.fps_base = fps, 1.0
    r.film_transparent = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    ee = scene.eevee
    ee.taa_render_samples = samples
    _set_attrs(ee, shadow_resolution_scale=q['shadow'], use_volumetric_shadows=False)
    _set_attrs(r, use_motion_blur=False, compositor_device='GPU')   # GPU compositor (fog/grade)
    scene['render_quality'] = QUALITY
    for attr, val in (('use_raytracing', False), ('use_shadows', True),
                      ('use_gtao', False), ('use_bloom', False)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    if STYLE == 'soft':
        # screen-space GI/AO + soft shadows; AgX for a gentle film roll-off
        _set_attrs(ee, use_raytracing=True, ray_tracing_method='SCREEN', use_fast_gi=True,
                   fast_gi_method='GLOBAL_ILLUMINATION', shadow_ray_count=q['rays'],
                   shadow_step_count=q['steps'], use_shadow_jitter_viewport=False,
                   fast_gi_resolution=q['gi'], fast_gi_step_count=q['gi_steps'])
        rto = getattr(ee, 'ray_tracing_options', None)
        if rto is not None:
            _set_attrs(rto, resolution_scale=q['trace'], use_denoise=True)
        try:
            scene.view_settings.view_transform = 'AgX'
            # 'Punchy' keeps the palette saturated (Medium High Contrast washed the
            # orange fur out in the first soft test render)
            scene.view_settings.look = 'AgX - Punchy'
        except TypeError:
            try:
                scene.view_settings.look = 'AgX - Medium High Contrast'
            except TypeError:
                pass
    return scene


def setup_world(bg='#cfe8f5', ambient=0.35, sky_top=None, fog=0.45, fog_start=9.0, fog_depth=45.0):
    """Camera rays see `bg`; lighting only gets a dim `ambient` share of it.
    Soft style: the camera sees a sky gradient (`bg` at the horizon -> `sky_top`
    overhead), distant scenery fades into the horizon colour (mist-pass fog, `fog`
    = max strength) and the frame gets a warm-highlight / teal-shadow grade."""
    soft = STYLE == 'soft'
    if soft:
        ambient = max(ambient, 0.55)   # soft look: more sky bounce in the shadows
    scene = bpy.context.scene
    world = bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    path = nt.nodes.new('ShaderNodeLightPath')
    cam_bg = nt.nodes.new('ShaderNodeBackground')
    cam_bg.inputs['Color'].default_value = rgba(bg)
    if soft:
        top = sky_top or _sky_top_for(bg)
        coord = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(coord.outputs['Generated'], sep.inputs[0])   # world: view direction
        rng = nt.nodes.new('ShaderNodeMapRange')
        rng.interpolation_type = 'SMOOTHSTEP'
        rng.inputs['From Min'].default_value = 0.0
        rng.inputs['From Max'].default_value = 0.55
        nt.links.new(sep.outputs['Z'], rng.inputs['Value'])
        nt.links.new(_mix(nt.nodes, nt.links, rng.outputs[0], rgba(bg), rgba(top)),
                     cam_bg.inputs['Color'])
    amb_bg = nt.nodes.new('ShaderNodeBackground')
    amb_bg.inputs['Color'].default_value = rgba(bg)
    amb_bg.inputs['Strength'].default_value = ambient
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(path.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(amb_bg.outputs[0], mix.inputs[1])
    nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    if soft:
        _soft_grade(scene, world, bg, fog, fog_start, fog_depth)
    return world


def _sky_top_for(bg):
    """A deeper, more saturated blue for the zenith than the horizon colour."""
    h = bg.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return '#%02x%02x%02x' % (int(r * 0.55), int(g * 0.78), min(255, int(b * 1.0)))


def _soft_grade(scene, world, fog_hex, fog, fog_start, fog_depth):
    """Compositor: depth fog from the mist pass, then a gentle colour grade (lift ->
    teal in the shadows, gain -> warm in the highlights). Skipped with a warning
    where this Blender's compositor API differs (it changed in Blender 5)."""
    try:
        ms = world.mist_settings
        ms.start, ms.depth, ms.falloff = fog_start, fog_depth, 'LINEAR'
        bpy.context.view_layer.use_pass_mist = True
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        rl = tree.nodes.new('CompositorNodeRLayers')
        comp = tree.nodes.new('CompositorNodeComposite')
        amt = tree.nodes.new('CompositorNodeMath')
        amt.operation = 'MULTIPLY'
        amt.use_clamp = True
        tree.links.new(rl.outputs['Mist'], amt.inputs[0])
        amt.inputs[1].default_value = fog
        fogmix = tree.nodes.new('CompositorNodeMixRGB')
        fogmix.blend_type = 'MIX'
        tree.links.new(amt.outputs[0], fogmix.inputs[0])
        tree.links.new(rl.outputs['Image'], fogmix.inputs[1])
        fogmix.inputs[2].default_value = rgba(fog_hex)
        tree.links.new(fogmix.outputs[0], comp.inputs['Image'])   # fog works even if grade fails
    except (AttributeError, KeyError, RuntimeError, TypeError) as e:   # Blender 5 API
        print(f'[common] fog + colour grade skipped: {e}')
        try:
            scene.use_nodes = False        # never leave a half-built compositor (black frames)
        except (AttributeError, TypeError):
            pass
        return
    try:
        cb = tree.nodes.new('CompositorNodeColorBalance')
        cb.correction_method = 'LIFT_GAMMA_GAIN'
        lift, gain = (0.975, 1.0, 1.03), (1.045, 1.01, 0.955)
        if hasattr(cb, 'lift'):
            cb.lift, cb.gain = lift, gain
        else:                              # newer Blender: values are node inputs
            _set_inputs(cb, Lift=lift + (1.0,), Gain=gain + (1.0,))
        img_in = cb.inputs.get('Image') or cb.inputs[1]
        tree.links.new(fogmix.outputs[0], img_in)
        tree.links.new(cb.outputs[0], comp.inputs['Image'])
    except (AttributeError, KeyError, RuntimeError, TypeError, IndexError) as e:
        print(f'[common] colour grade skipped (fog kept): {e}')


def look_rotation(direction, track='-Z', up='Y'):
    return Vector(direction).normalized().to_track_quat(track, up).to_euler()


def add_camera(location=(0, -3.6, 0.85), target=(0, 0, 0.6), lens=50, name='Camera'):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_fit = 'AUTO'
    data.clip_start, data.clip_end = 0.05, 200
    cam = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = look_rotation(Vector(target) - Vector(location))
    bpy.context.scene.camera = cam
    return cam


def aim(obj, target):
    obj.rotation_euler = look_rotation(Vector(target) - obj.location)


def add_sun(name, direction, strength, shadow=True, angle_deg=1.0, color='#ffffff'):
    data = bpy.data.lights.new(name, 'SUN')
    data.energy = strength
    data.color = rgba(color)[:3]
    data.angle = math.radians(angle_deg)
    data.use_shadow = shadow
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = look_rotation(direction)   # sun shines along its -Z
    return obj


def add_lights(key_strength=2.2, fill_strength=0.45):
    """Key sun from camera-left/front/top with shadows, soft fill from the right.
    Soft style: wide sun discs (soft shadow edges), brighter fill and a warm rim
    light from behind that makes the fur sheen glow along the silhouette."""
    if STYLE == 'soft':
        key = add_sun('Key', (0.55, 0.75, -0.75), key_strength * 1.35, shadow=True,
                      angle_deg=14.0, color='#ffe7c7')     # warm sun
        fill = add_sun('Fill', (-0.8, 0.45, -0.25), fill_strength * 1.8, shadow=False,
                       angle_deg=30.0, color='#cfe1ff')     # cool sky fill
        rim = add_sun('Rim', (-0.35, -0.85, -0.40), 2.4, shadow=False, angle_deg=8.0,
                      color='#ffe2b8')
        return key, fill, rim
    key = add_sun('Key', (0.55, 0.75, -0.75), key_strength, shadow=True, color='#fff4e2')
    fill = add_sun('Fill', (-0.8, 0.45, -0.25), fill_strength, shadow=False, color='#dfeeff')
    return key, fill


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------
def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return nt, nt.nodes, nt.links


def _mix(nodes, links, fac, a, b, blend='MIX'):
    """Colour mix node; fac/a/b may be sockets or constant values."""
    m = nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend
    m.clamp_result = True
    for idx, val in ((0, fac), (6, a), (7, b)):
        sock = m.inputs[idx]
        if hasattr(val, 'is_output'):
            links.new(val, sock)
        else:
            sock.default_value = val
    return m.outputs[2]


def toon_material(name, base, layers=(), shade_tint=(0.80, 0.62, 0.58), band=0.45,
                  highlight=0.22, hi_band=0.86, flat=False):
    """Cel-shaded material: 2 tone bands + soft highlight, emitted unlit.

    base   : hex colour.
    layers : [(attribute_name, hex, threshold), ...] painted over the base where
             the mesh POINT float attribute exceeds threshold (fur markings).
    flat   : no shading at all (eye highlights, pupils, ink).
    """
    mat = bpy.data.materials.new(name)
    nt, nodes, links = _nodes(mat)
    out = nodes.new('ShaderNodeOutputMaterial')
    emit = nodes.new('ShaderNodeEmission')
    links.new(emit.outputs[0], out.inputs['Surface'])

    color = None
    base_rgba = rgba(base)
    for attr_name, hex_c, threshold in layers:
        attr = nodes.new('ShaderNodeAttribute')
        attr.attribute_type = 'GEOMETRY'
        attr.attribute_name = attr_name
        step = nodes.new('ShaderNodeMapRange')
        step.interpolation_type = 'LINEAR'
        step.clamp = True
        edge = 0.12 if STYLE == 'soft' else 0.02    # soft: blended fur markings
        step.inputs['From Min'].default_value = threshold - edge
        step.inputs['From Max'].default_value = threshold + edge
        links.new(attr.outputs['Fac'], step.inputs['Value'])
        color = _mix(nodes, links, step.outputs[0], color if color is not None else base_rgba,
                     rgba(hex_c))
    if color is None:
        rgb = nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = base_rgba
        color = rgb.outputs[0]

    if STYLE == 'soft':
        return _soft_surface(mat, nodes, links, out, emit, color, name, highlight, flat)

    if flat:
        links.new(color, emit.inputs['Color'])
        return mat

    diffuse = nodes.new('ShaderNodeBsdfDiffuse')
    diffuse.inputs['Color'].default_value = (1, 1, 1, 1)
    to_rgb = nodes.new('ShaderNodeShaderToRGB')
    links.new(diffuse.outputs[0], to_rgb.inputs[0])
    lum = nodes.new('ShaderNodeRGBToBW')
    links.new(to_rgb.outputs['Color'], lum.inputs[0])

    lit = nodes.new('ShaderNodeMapRange')          # shade -> base terminator
    lit.interpolation_type = 'SMOOTHSTEP'
    lit.inputs['From Min'].default_value = band - 0.03
    lit.inputs['From Max'].default_value = band + 0.03
    links.new(lum.outputs[0], lit.inputs['Value'])
    hi = nodes.new('ShaderNodeMapRange')           # base -> highlight
    hi.interpolation_type = 'SMOOTHSTEP'
    hi.inputs['From Min'].default_value = hi_band - 0.08
    hi.inputs['From Max'].default_value = hi_band + 0.08
    links.new(lum.outputs[0], hi.inputs['Value'])

    shade_col = _mix(nodes, links, 1.0, color, shade_tint + (1.0,), blend='MULTIPLY')
    shaded = _mix(nodes, links, lit.outputs[0], shade_col, color)
    hi_fac = nodes.new('ShaderNodeMath')
    hi_fac.operation = 'MULTIPLY'
    links.new(hi.outputs[0], hi_fac.inputs[0])
    hi_fac.inputs[1].default_value = highlight
    final = _mix(nodes, links, hi_fac.outputs[0], shaded, (1.0, 0.95, 0.85, 1.0), blend='SCREEN')
    links.new(final, emit.inputs['Color'])
    return mat


_CLOTH_SUFFIX = ('_top', '_bottom', '_shoe', '_sole', '_lace', '_cap', '_gamchha', '_ribbon',
                 '_collar', '_seam', '_drape', '_cup', '_glasses', '_stick')


def _soft_kind(lname, flat):
    if lname.endswith('_eye') or 'iris' in lname:
        return 'eye'
    if flat:
        return 'flat'
    if lname.startswith(('set_', 'ground')):
        return 'set'
    if 'nose' in lname or 'tongue' in lname:
        return 'gloss'
    if lname.endswith('_hair') or lname.endswith('_beard'):
        return 'hair'
    if 'skin' in lname or lname.endswith(('_arm', '_leg')):
        return 'skin'
    if lname.endswith(_CLOTH_SUFFIX):
        return 'cloth'
    return 'fur'


def _soft_surface(mat, nodes, links, out, emit, color, name, highlight, flat):
    """Soft style: Principled BSDF + small procedural textures.
    Fur  = matte + sheen (velvet edge glow) + a little subsurface, fine fuzz bump and
           patchy colour; hair = strand bands; cloth = weave bump; skin = warm light
           bleed; eyes and noses = glossy coat; scenery = per-material texture (grass
           patches, dirt, wood grain, corrugated tin, bamboo rings, stone cracks);
    flat parts (pupils, eye shines, mouth, brows, whiskers) keep a little self-light."""
    nodes.remove(emit)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    links.new(bsdf.outputs[0], out.inputs['Surface'])
    lname = name.lower()
    kind = _soft_kind(lname, flat)
    color = _saturate(nodes, links, color, {'fur': 1.20, 'cloth': 1.12, 'hair': 1.05, 'skin': 1.04,
                                            'set': 1.10, 'gloss': 1.10}.get(kind, 1.0))
    color = _soft_texture(nodes, links, bsdf, color, kind, lname)
    links.new(color, bsdf.inputs['Base Color'])
    if kind == 'eye':
        _set_inputs(bsdf, Roughness=0.18, Coat_Weight=1.0, Coat_Roughness=0.03,
                    Specular_IOR_Level=0.5)
    elif kind == 'flat':
        _set_inputs(bsdf, Roughness=0.35, Emission_Strength=0.35)
        links.new(color, bsdf.inputs['Emission Color'])
    elif kind == 'gloss':                               # pink nose, tongue: wet gloss
        _set_inputs(bsdf, Roughness=0.30, Coat_Weight=0.7, Coat_Roughness=0.08,
                    Subsurface_Weight=0.15, Subsurface_Scale=0.02, Specular_IOR_Level=0.5)
    elif kind == 'set':
        key = lname.split('set_', 1)[-1]
        if 'water' in key:
            _set_inputs(bsdf, Roughness=0.08, Specular_IOR_Level=0.6)
        elif key in ('tin', 'kettle'):
            _set_inputs(bsdf, Metallic=0.55 if key == 'tin' else 0.8,
                        Roughness=0.42 if key == 'tin' else 0.28)
        else:
            _set_inputs(bsdf, Roughness=0.85, Specular_IOR_Level=0.2,
                        Sheen_Weight=0.25 if key.startswith(('leaf', 'palm', 'grass', 'hill')) else 0.0)
    elif kind == 'skin':                                # people: warm light bleed
        _set_inputs(bsdf, Roughness=0.5, Subsurface_Weight=0.25, Subsurface_Radius=(1.0, 0.4, 0.25),
                    Subsurface_Scale=0.03, Sheen_Weight=0.15, Specular_IOR_Level=0.35)
    elif kind == 'hair':
        _set_inputs(bsdf, Roughness=0.38, Sheen_Weight=0.35, Sheen_Tint=(1.0, 0.85, 0.7, 1.0),
                    Specular_IOR_Level=0.45, Coat_Weight=0.15, Coat_Roughness=0.25)
    elif kind == 'cloth':
        _set_inputs(bsdf, Roughness=0.82, Sheen_Weight=0.45, Sheen_Roughness=0.5,
                    Specular_IOR_Level=0.2)
    else:                                               # fur: velvet sheen
        _set_inputs(bsdf, Roughness=max(0.25, min(0.8, 0.78 - 1.2 * highlight)),
                    Sheen_Weight=0.65, Sheen_Roughness=0.40, Sheen_Tint=(1.0, 0.92, 0.82, 1.0),
                    Subsurface_Weight=0.10, Subsurface_Radius=(1.0, 0.45, 0.25),
                    Subsurface_Scale=0.04, Specular_IOR_Level=0.30)
    return mat


def _saturate(nodes, links, color, amount):
    if abs(amount - 1.0) < 1e-3:
        return color
    hs = nodes.new('ShaderNodeHueSaturation')
    hs.inputs['Hue'].default_value = 0.5
    hs.inputs['Saturation'].default_value = amount
    hs.inputs['Value'].default_value = 1.0
    hs.inputs['Fac'].default_value = 1.0
    links.new(color, hs.inputs['Color'])
    return hs.outputs['Color']


def _coords(nodes, links, stretch=(1.0, 1.0, 1.0)):
    tc = nodes.new('ShaderNodeTexCoord')
    if stretch == (1.0, 1.0, 1.0):
        return tc.outputs['Object']
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs[0]


def _noise(nodes, links, scale, detail=4.0, rough=0.55, stretch=(1.0, 1.0, 1.0)):
    n = nodes.new('ShaderNodeTexNoise')
    _set_inputs(n, Scale=scale, Detail=detail, Roughness=rough)
    links.new(_coords(nodes, links, stretch), n.inputs['Vector'])
    return n.outputs['Fac']


def _wave(nodes, links, scale, direction='X', distortion=6.0, detail=3.0, rings=False):
    w = nodes.new('ShaderNodeTexWave')
    w.wave_type = 'RINGS' if rings else 'BANDS'
    if rings:
        w.rings_direction = direction
    else:
        w.bands_direction = direction
    _set_inputs(w, Scale=scale, Distortion=distortion, Detail=detail)
    links.new(_coords(nodes, links), w.inputs['Vector'])
    return w.outputs['Fac']


def _cracks(nodes, links, scale):
    v = nodes.new('ShaderNodeTexVoronoi')
    v.feature = 'DISTANCE_TO_EDGE'
    _set_inputs(v, Scale=scale)
    links.new(_coords(nodes, links), v.inputs['Vector'])
    return v.outputs['Distance']


def _vary(nodes, links, color, fac, lo, hi, src_min=0.3, src_max=0.7):
    """Multiply `color` by `fac` remapped to lo..hi (patchy / grainy colour)."""
    mr = nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = src_min
    mr.inputs['From Max'].default_value = src_max
    mr.inputs['To Min'].default_value = lo
    mr.inputs['To Max'].default_value = hi
    links.new(fac, mr.inputs['Value'])
    return _mix(nodes, links, 1.0, color, mr.outputs[0], blend='MULTIPLY')


def _bump(nodes, links, bsdf, height, strength, distance=0.01):
    b = nodes.new('ShaderNodeBump')
    _set_inputs(b, Strength=strength, Distance=distance)
    links.new(height, b.inputs['Height'])
    links.new(b.outputs['Normal'], bsdf.inputs['Normal'])


def _soft_texture(nodes, links, bsdf, color, kind, lname):
    """Procedural detail per material kind (object-space, so it sticks to the part)."""
    if kind == 'fur':
        color = _vary(nodes, links, color, _noise(nodes, links, 14.0, 3.0), 0.90, 1.08)
        _bump(nodes, links, bsdf, _noise(nodes, links, 160.0, 6.0, 0.7), 0.12, 0.002)
    elif kind == 'hair':
        strands = _wave(nodes, links, 55.0, 'Z', distortion=7.0, detail=4.0)
        color = _vary(nodes, links, color, strands, 0.78, 1.15)
        _bump(nodes, links, bsdf, strands, 0.25, 0.003)
    elif kind == 'cloth':
        color = _vary(nodes, links, color, _noise(nodes, links, 8.0, 2.0), 0.95, 1.03)
        _bump(nodes, links, bsdf, _noise(nodes, links, 420.0, 2.0), 0.06, 0.001)
    elif kind == 'skin':
        _bump(nodes, links, bsdf, _noise(nodes, links, 260.0, 2.0), 0.02, 0.001)
    elif kind == 'set':
        key = lname.split('set_', 1)[-1]
        if key.startswith(('grass', 'hill')) or lname.startswith('ground'):
            color = _vary(nodes, links, color, _noise(nodes, links, 0.6, 2.0), 0.80, 1.12)
            color = _vary(nodes, links, color, _noise(nodes, links, 6.0, 3.0), 0.92, 1.05)
            _bump(nodes, links, bsdf, _noise(nodes, links, 40.0, 4.0), 0.15, 0.02)
        elif key in ('earth', 'path', 'bank', 'clay'):
            color = _vary(nodes, links, color, _noise(nodes, links, 1.5, 3.0), 0.84, 1.08)
            color = _vary(nodes, links, color, _noise(nodes, links, 30.0, 2.0), 0.92, 1.05)
            _bump(nodes, links, bsdf, _noise(nodes, links, 25.0, 5.0), 0.25, 0.02)
        elif key in ('wood', 'door', 'trunk', 'bamboo'):
            if key == 'bamboo':
                fac = _wave(nodes, links, 3.0, 'Z', distortion=0.5, detail=1.0)
            else:
                fac = _wave(nodes, links, 5.0 if key != 'trunk' else 9.0,
                            'Z' if key == 'wood' else 'X', distortion=9.0, detail=4.0)
            color = _vary(nodes, links, color, fac, 0.78, 1.10, 0.2, 0.8)
            _bump(nodes, links, bsdf, fac, 0.5 if key == 'trunk' else 0.25, 0.01)
        elif key == 'tin':
            ridges = _wave(nodes, links, 40.0, 'X', distortion=0.0, detail=0.0)
            color = _vary(nodes, links, color, _noise(nodes, links, 2.0, 4.0), 0.80, 1.06)
            _bump(nodes, links, bsdf, ridges, 0.6, 0.02)
        elif key in ('mud_wall', 'wall_trim'):
            color = _vary(nodes, links, color, _noise(nodes, links, 4.0, 4.0), 0.88, 1.06)
            _bump(nodes, links, bsdf, _noise(nodes, links, 12.0, 5.0), 0.20, 0.02)
        elif key == 'stone':
            cr = _cracks(nodes, links, 3.0)
            color = _vary(nodes, links, color, cr, 0.65, 1.0, 0.0, 0.06)
            _bump(nodes, links, bsdf, cr, 0.4, 0.01)
        elif key.startswith(('leaf', 'palm', 'bush')):
            color = _vary(nodes, links, color, _noise(nodes, links, 3.0, 3.0), 0.80, 1.10)
            _bump(nodes, links, bsdf, _noise(nodes, links, 20.0, 4.0), 0.30, 0.02)
        elif 'water' in key:
            _bump(nodes, links, bsdf, _noise(nodes, links, 3.0, 2.0), 0.15, 0.02)
    return color


def gradient_material(name, inner, outer, attr_name, flat=True):
    """Flat colour ramp driven by a POINT attribute (0 -> inner, 1 -> outer)."""
    mat = bpy.data.materials.new(name)
    nt, nodes, links = _nodes(mat)
    out = nodes.new('ShaderNodeOutputMaterial')
    emit = nodes.new('ShaderNodeEmission')
    attr = nodes.new('ShaderNodeAttribute')
    attr.attribute_type = 'GEOMETRY'
    attr.attribute_name = attr_name
    col = _mix(nodes, links, attr.outputs['Fac'], rgba(inner), rgba(outer))
    if STYLE == 'soft':
        return _soft_surface(mat, nodes, links, out, emit, col, name, 0.0, False)
    links.new(col, emit.inputs['Color'])
    links.new(emit.outputs[0], out.inputs['Surface'])
    return mat


_INK_CACHE = {}


def ink_material(color=INK):
    """Back-face-only material for inverted-hull outlines."""
    if color in _INK_CACHE and _INK_CACHE[color].name in bpy.data.materials:
        return _INK_CACHE[color]
    mat = bpy.data.materials.new('Ink' + color)
    nt, nodes, links = _nodes(mat)
    out = nodes.new('ShaderNodeOutputMaterial')
    emit = nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = rgba(color)
    links.new(emit.outputs[0], out.inputs['Surface'])
    mat.use_backface_culling = True
    if hasattr(mat, 'use_backface_culling_shadow'):
        mat.use_backface_culling_shadow = True
    _INK_CACHE[color] = mat
    return mat


def add_outline(obj, thickness=0.012, color=INK):
    """Inverted-hull ink line: solidify shell with flipped normals + ink slots.
    Soft style: no ink lines (returns None)."""
    if STYLE == 'soft':
        return None
    mats = obj.data.materials
    n = max(1, len(mats))
    if len(mats) == 0:
        mats.append(toon_material(obj.name + '_mat', '#888888'))
    ink = ink_material(color)
    for _ in range(n):
        mats.append(ink)
    mod = obj.modifiers.new('Outline', 'SOLIDIFY')
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.use_even_offset = False
    mod.material_offset = n
    return mod


def assign(obj, *materials):
    for m in materials:
        obj.data.materials.append(m)
    return obj


# --------------------------------------------------------------------------
# Ground
# --------------------------------------------------------------------------
def add_ground(color='#e8dcc0', size=400.0, name='Ground'):
    """Big toon-shaded plane; sun shadows land on it as crisp cartoon shadows."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    obj = bm_object(bm, name, smooth=False)
    assign(obj, toon_material(name + '_mat', color, band=0.40, highlight=0.0,
                              shade_tint=(0.80, 0.74, 0.78)))
    return obj


def add_contact_shadow(radius=0.55, opacity=0.35, scale=(1.0, 1.0), name='ContactShadow'):
    """Soft dark disc on the ground under a character (parent it to the rig root)."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=False, segments=48, radius=radius)
    obj = bm_object(bm, name, smooth=False)
    obj.scale = (scale[0], scale[1], 1.0)
    obj.location.z = 0.002
    mat = bpy.data.materials.new(name + '_mat')
    nt, nodes, links = _nodes(mat)
    out = nodes.new('ShaderNodeOutputMaterial')
    tex = nodes.new('ShaderNodeTexGradient')
    tex.gradient_type = 'SPHERICAL'
    coord = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1.0 / radius, 1.0 / radius, 1.0)
    links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    links.new(mapping.outputs[0], tex.inputs['Vector'])
    alpha = nodes.new('ShaderNodeMath')
    alpha.operation = 'MULTIPLY'
    links.new(tex.outputs['Fac'], alpha.inputs[0])
    alpha.inputs[1].default_value = opacity
    dark = nodes.new('ShaderNodeEmission')
    dark.inputs['Color'].default_value = rgba('#5a4636')
    clear = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(alpha.outputs[0], mix.inputs['Fac'])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(dark.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    obj.visible_shadow = False
    assign(obj, mat)
    return obj


# --------------------------------------------------------------------------
# Mesh builders
# --------------------------------------------------------------------------
def bm_object(bm, name, smooth=True, collection=None):
    if smooth:
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def transform_bm(bm, func):
    for v in bm.verts:
        v.co = func(v.co.copy())


def ellipsoid_bm(radii, subdiv=4, center=(0, 0, 0), deform=None):
    """Icosphere scaled to `radii`, optional deform(co_normalised) -> co_normalised."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    r = Vector(radii)
    c = Vector(center)
    for v in bm.verts:
        n = v.co.copy()
        if deform:
            n = deform(n)
        v.co = Vector((n.x * r.x, n.y * r.y, n.z * r.z)) + c
    return bm


def ellipsoid(name, radii, center=(0, 0, 0), subdiv=4, deform=None):
    return bm_object(ellipsoid_bm(radii, subdiv, center, deform), name)


def _frames(points):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    pts = [Vector(p) for p in points]
    tangents = []
    for i in range(len(pts)):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        tangents.append((b - a).normalized())
    ref = Vector((1, 0, 0)) if abs(tangents[0].x) < 0.9 else Vector((0, 1, 0))
    normal = tangents[0].cross(ref).normalized()
    frames = []
    for t in tangents:
        normal = (normal - t * normal.dot(t)).normalized()
        frames.append((t, normal, t.cross(normal)))
    return pts, frames


def smooth_path(points, samples=48):
    """Catmull-Rom resample of control points -> (points, param t in 0..1)."""
    P = [Vector(p) for p in points]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    segs = len(P) - 3
    for i in range(samples):
        u = i / (samples - 1) * segs
        k = min(int(u), segs - 1)
        s = u - k
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * s * s * s))
    return out


def tube_bm(points, radius_fn, segments=24, cap_rings=6):
    """Round-capped tube along a polyline. radius_fn(t in 0..1) -> radius.

    Returns (bm, param) where param[vert.index] is the 0..1 position along the
    path (handy for weights and markings).
    """
    pts, frames = _frames(points)
    seg_len = [0.0]
    for a, b in zip(pts, pts[1:]):
        seg_len.append(seg_len[-1] + (b - a).length)
    total = seg_len[-1] or 1.0
    rings = []   # (center, tangent, normal, binormal, radius, t)
    r0, r1 = radius_fn(0.0), radius_fn(1.0)
    t0, n0, b0 = frames[0]
    for k in range(cap_rings, 0, -1):
        ang = k / cap_rings * math.pi / 2
        rings.append((pts[0] - t0 * r0 * math.sin(ang), t0, n0, b0, r0 * math.cos(ang), 0.0))
    for p, (t, n, b), L in zip(pts, frames, seg_len):
        rings.append((p, t, n, b, radius_fn(L / total), L / total))
    t1, n1, b1 = frames[-1]
    for k in range(1, cap_rings + 1):
        ang = k / cap_rings * math.pi / 2
        rings.append((pts[-1] + t1 * r1 * math.sin(ang), t1, n1, b1, r1 * math.cos(ang), 1.0))

    bm = bmesh.new()
    param = []
    start = bm.verts.new(rings[0][0] - rings[0][1] * rings[0][4])
    param.append(0.0)
    ring_verts = []
    for c, t, n, b, r, tt in rings:
        ring = []
        for s in range(segments):
            a = 2 * math.pi * s / segments
            ring.append(bm.verts.new(c + (n * math.cos(a) + b * math.sin(a)) * r))
            param.append(tt)
        ring_verts.append(ring)
    end = bm.verts.new(rings[-1][0] + rings[-1][1] * rings[-1][4])
    param.append(1.0)
    for s in range(segments):
        s2 = (s + 1) % segments
        bm.faces.new((start, ring_verts[0][s2], ring_verts[0][s]))
        bm.faces.new((end, ring_verts[-1][s], ring_verts[-1][s2]))
    for ra, rb in zip(ring_verts, ring_verts[1:]):
        for s in range(segments):
            s2 = (s + 1) % segments
            bm.faces.new((ra[s], ra[s2], rb[s2], rb[s]))
    bm.verts.index_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, param


def set_point_attr(obj, name, values):
    """Store one float per vertex (fur markings, gradients) for toon layers."""
    mesh = obj.data
    if name in mesh.attributes:
        mesh.attributes.remove(mesh.attributes[name])
    attr = mesh.attributes.new(name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', list(values))
    return attr


def point_attr_from(obj, name, func):
    """func(vertex_co) -> float, evaluated on the object's rest mesh."""
    return set_point_attr(obj, name, [func(v.co) for v in obj.data.vertices])


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------
def render_still(path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t


def render_frame_list(frames, out_dir, prefix='f_', digits=4, on_frame=None):
    """Render the given frame numbers into out_dir/<prefix><frame>.png, fast.

    Contiguous runs are rendered as ONE animation job each (Blender keeps the render
    engine, scene sync and compiled shaders between frames, instead of starting a
    fresh still render per frame). Still resumable: every frame is written as soon
    as it is done. on_frame(frame, seconds) is called after each written frame.
    Returns {frame: seconds} (wall time between consecutive writes; the first frame
    of a run includes engine start-up).
    """
    scene = bpy.context.scene
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    frames = sorted(set(int(f) for f in frames))
    if not frames:
        return {}
    runs, a = [], frames[0]
    for prev, f in zip(frames, frames[1:]):
        if f != prev + 1:
            runs.append((a, prev))
            a = f
    runs.append((a, frames[-1]))
    r = scene.render
    saved = (scene.frame_start, scene.frame_end, scene.frame_step, r.filepath,
             r.use_file_extension, r.use_overwrite, r.use_placeholder)
    times, clock = {}, {'t': time.perf_counter()}

    def _written(sc, *_):
        now = time.perf_counter()
        f = sc.frame_current
        times[f] = now - clock['t']
        clock['t'] = now
        if on_frame:
            on_frame(f, times[f])

    bpy.app.handlers.render_write.append(_written)
    try:
        r.filepath = os.path.join(out_dir, prefix + '#' * digits)
        r.use_file_extension, r.use_overwrite, r.use_placeholder = True, True, False
        for a, b in runs:
            scene.frame_end = max(b, scene.frame_end)
            scene.frame_start = a
            scene.frame_end = b
            scene.frame_step = 1
            clock['t'] = time.perf_counter()
            bpy.ops.render.render(animation=True)
    finally:
        if _written in bpy.app.handlers.render_write:
            bpy.app.handlers.render_write.remove(_written)
        scene.frame_end = max(saved[1], scene.frame_end)
        scene.frame_start = saved[0]
        scene.frame_end = saved[1]
        scene.frame_step = saved[2]
        (r.filepath, r.use_file_extension, r.use_overwrite, r.use_placeholder) = saved[3:]
    return times


def frame_ok(path):
    """True when `path` is a complete PNG (a frame cut off by a killed run is not)."""
    try:
        size = os.path.getsize(path)
        if size < 64:
            return False
        with open(path, 'rb') as fh:
            head = fh.read(8)
            fh.seek(-12, os.SEEK_END)
            tail = fh.read(12)
        return head == b'\x89PNG\r\n\x1a\n' and b'IEND' in tail
    except OSError:
        return False


def scene_stats():
    """Mesh objects and polygon count of the scene (render budget guard, UPGRADE-SOFT P6)."""
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    return {'mesh_objects': len(meshes), 'polygons': sum(len(o.data.polygons) for o in meshes),
            'density': DENSITY}


def render_frames(out_dir, start, end, prefix='f_', skip_existing=True, log=print):
    """Render frames start..end (resumable: existing PNGs are skipped). Returns {frame: seconds}."""
    out_dir = os.path.abspath(out_dir)
    todo = [f for f in range(start, end + 1)
            if not (skip_existing and frame_ok(os.path.join(out_dir, f'{prefix}{f:04d}.png')))]
    return render_frame_list(todo, out_dir, prefix, 4,
                             on_frame=lambda f, dt: log(f'frame {f}/{end}  {dt:.2f}s'))


def gpu_name():
    try:
        import gpu
        return gpu.platform.renderer_get()
    except Exception:  # noqa: BLE001 — informational only
        return 'unknown'


def basic_scene(width=VERTICAL[0], height=VERTICAL[1], samples=16):
    """Empty test stage: Eevee, world, camera, key+fill, ground."""
    reset_scene()
    setup_render(width, height, samples=samples)
    setup_world()
    add_lights()
    add_ground()
    cam = add_camera()
    return cam


def _main():
    args = script_args()
    out = args[args.index('--out') + 1] if '--out' in args else 'renders/common_test.png'
    basic_scene()
    # a toon sphere + cube so shading, outline and shadow are all visible
    ball = ellipsoid('TestBall', (0.35, 0.35, 0.35), center=(0, 0, 0.45), subdiv=4)
    assign(ball, toon_material('TestBall_mat', '#f7a94b'))
    add_outline(ball)
    add_contact_shadow(radius=0.45)
    secs = render_still(out)
    print(f'[common] rendered {out} in {secs:.2f}s  gpu={gpu_name()}  '
          f'engine={bpy.context.scene.render.engine}')


if __name__ == '__main__':
    _main()
