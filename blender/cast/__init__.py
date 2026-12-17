"""cast — registry of the locked পুচুর উল্টা বুঝ cast as 3D builders.

    import cast
    rig = cast.build('arif', location=(1, 0, 0))

Names follow the 2D pipeline speakers (aliases: karim, chacha, dadu).
STATUS records Tanvir's approval per character: everything starts as
'draft'. Set to 'approved YYYY-MM-DD' only when he approves the rendered sheet.
"""
from . import specs

CAST = {
    'puchu': {'label_bn': 'পুচু', 'builder': 'puchu', 'voice': 'Zephyr'},
    'arif': {'label_bn': 'আরিফ', 'builder': 'human', 'spec': specs.ARIF},
    'mitu': {'label_bn': 'মিতু', 'builder': 'human', 'spec': specs.MITU},
    'rasel': {'label_bn': 'রাসেল', 'builder': 'human', 'spec': specs.RASEL},
    'ma': {'label_bn': 'মা', 'builder': 'human', 'spec': specs.MA},
    'rahim-dadu': {'label_bn': 'রহিম দাদু', 'builder': 'human', 'spec': specs.RAHIM_DADU},
    'karim-chacha': {'label_bn': 'করিম চাচা', 'builder': 'human', 'spec': specs.KARIM_CHACHA},
    'bhulu': {'label_bn': 'ভুলু', 'builder': 'critter', 'spec': specs.BHULU},
    'mini': {'label_bn': 'মিনি', 'builder': 'critter', 'spec': specs.MINI},
}
ALIASES = {'karim': 'karim-chacha', 'chacha': 'karim-chacha', 'dadu': 'rahim-dadu',
           'rahim': 'rahim-dadu', 'mother': 'ma'}
ORDER = ['puchu', 'arif', 'rahim-dadu', 'mitu', 'ma', 'rasel', 'karim-chacha', 'bhulu', 'mini']

STATUS = {name: 'draft' for name in CAST}   # Tanvir approval per character


def canonical(name):
    n = (name or '').strip().lower().replace('_', '-').replace(' ', '-')
    n = ALIASES.get(n, n)
    if n not in CAST:
        raise KeyError(f'unknown cast member {name!r}; known: {", ".join(CAST)}')
    return n


KIND = {'puchu': 'quadruped', 'human': 'biped', 'critter': 'quadruped'}


def source(name):
    """'imported' when a hand-made model file exists (assets3d/<id>/<id>.blend), else 'procedural'."""
    from . import imported
    return 'imported' if imported.available(canonical(name)) else 'procedural'


def build(name, location=(0, 0, 0), procedural=False):
    """Hand-made model if its file exists (see blender/MODEL-SPEC.md), else the
    procedural one. procedural=True forces the code-built model (templates, fallback)."""
    n = canonical(name)
    entry = CAST[n]
    if not procedural and source(n) == 'imported':
        from .imported import build_imported
        spec = dict(entry.get('spec') or {})
        if entry['builder'] == 'puchu':
            spec.update(name='Puchu', gait_T=0.70, gait_A=22.0)
        rig = build_imported(n, KIND[entry['builder']], spec, location=location)
        rig['cast_id'] = n
        rig['cast_source'] = 'imported'
        return rig
    if entry['builder'] == 'puchu':
        import puchu_model
        rig = puchu_model.build_puchu(location=location)
        _puchu_meta(rig, puchu_model)
    elif entry['builder'] == 'human':
        from .humanoid import build_human
        rig = build_human(entry['spec'], location=location)
    else:
        from .critter import build_critter
        rig = build_critter(entry['spec'], location=location)
    rig['cast_id'] = n
    rig['cast_source'] = 'procedural'
    return rig


def _puchu_meta(rig, P):
    """Puchu's module predates the shared kit: add the shared metadata."""
    rig['cast_name'] = 'Puchu'
    rig['cast_kind'] = 'quadruped'
    rig['gait'] = 'walk'
    rig['height'] = 1.31
    rig['hip_z'] = 0.42
    rig['gait_T'] = 0.70
    rig['gait_A'] = 22.0
    p, n = P.head_surface(0.0, P.MOUTH_Z)
    rig['mouth_rest'] = list(p + n * 0.01 + type(p)((0, 0, -0.02)))
    rig['head_top'] = [0.0, P.HEAD_C.y, P.HEAD_C.z + P.HEAD_R.z]
