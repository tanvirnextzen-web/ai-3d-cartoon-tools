"""spotmap.py — Shimulpara spot layout + 2D background name mapping (pure Python, no bpy).

Shared by sets/shimulpara.py (Blender) and pipeline/build_timeline.py.
"""
SPOTS = {
    'uthan': {'origin': (0.0, 0.0), 'label_bn': 'উঠান'},
    'pukur': {'origin': (16.0, 0.0), 'label_bn': 'পুকুর'},
    'chadokan': {'origin': (-16.0, 0.0), 'label_bn': 'চা-দোকান'},
    'rasta': {'origin': (32.0, 0.0), 'label_bn': 'রাস্তা'},
}
BG_TO_SPOT = {'uthan': 'uthan', 'pukur': 'pukur', 'pond': 'pukur', 'ghat': 'pukur',
              'chadokan': 'chadokan', 'cha-dokan': 'chadokan', 'tea': 'chadokan',
              'rasta': 'rasta', 'gramer-rasta': 'rasta', 'path': 'rasta'}


def spot_for_bg(bg):
    """'bg-uthan-new' -> 'uthan'; unknown/empty -> 'uthan'; spot names pass through."""
    if not bg:
        return 'uthan'
    key = bg.lower().replace('bg-', '').replace('-new', '')
    if key in SPOTS:
        return key
    return BG_TO_SPOT.get(key, 'uthan')
