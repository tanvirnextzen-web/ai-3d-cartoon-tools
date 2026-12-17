"""specs.py — locked-cast descriptions turned into model specs.

Source of truth for identity: cartoon/characters/CAST-LOCKED.md + the locked
model sheets. Colours below follow those notes (Arif's from his PROFILE.md).
Voices: only Puchu=Zephyr, Arif=Puck, Ma=Sulafat are decided; None = Tanvir to pick.
Every 3D model is a DRAFT until Tanvir approves it (plan rule 5); change only
what he names, and keep the approved version as fallback.
"""

ARIF = {   # 9yo boy, curly hair, coral tee + yellow stripe, navy shorts, navy sneakers
    # 2026-12-17 UPGRADE-SOFT P1 (identity/outfit unchanged, Tanvir chose the locked
    # sheet over a hoodie redesign): bigger head + glossy eyes, chubby cheeks, curly
    # clump hair with warm highlight, collar/sleeve/shorts hems, pocket seams, cloth
    # folds, fingers, sneakers with sole + laces, thicker limbs ('detail').
    # Fallback = the pre-upgrade version: git tag cast-v0.
    'name': 'Arif', 'label_bn': 'আরিফ', 'voice': 'Puck', 'detail': True,
    'skin': '#f6c08e', 'hair': '#2b1a12', 'hair_hi': '#6e4630', 'hair_style': 'curly',
    'eye_in': '#9a6a3e', 'eye_out': '#2e170a', 'eye_r': 0.066, 'eye_sep': 0.095,
    'head_r': (0.27, 0.25, 0.28), 'cheeks': 0.07, 'thigh': 0.24, 'shin': 0.24, 'torso': 0.36,
    'hip_w': 0.085, 'shoulder_w': 0.19, 'torso_r': (0.165, 0.12),
    'arm_upper': 0.19, 'arm_lower': 0.18, 'arm_r': 0.050, 'leg_r': 0.066, 'neck_r': 0.050,
    'top': {'color': '#ff7a58', 'stripe': '#ffd968', 'stripe_at': 0.55, 'sleeve': 'short'},
    'bottom': {'type': 'shorts', 'color': '#2a4a7d'},
    'shoes': {'color': '#2c4f8c', 'sole': '#ffffff', 'type': 'sneaker'},
    'gait_T': 0.9, 'gait_A': 24.0,
}

MITU = {   # 7yo sister, braids with ribbons, yellow frock
    'name': 'Mitu', 'label_bn': 'মিতু', 'voice': None,
    'skin': '#f4bd8c', 'hair': '#1f130d', 'hair_style': 'braids', 'ribbon': '#e8384f',
    'head_r': (0.24, 0.22, 0.25), 'thigh': 0.20, 'shin': 0.20, 'torso': 0.30,
    'hip_w': 0.075, 'shoulder_w': 0.165, 'torso_r': (0.15, 0.11),
    'arm_upper': 0.16, 'arm_lower': 0.15, 'leg_r': 0.052, 'arm_r': 0.038,
    'top': {'color': '#ffd54a', 'sleeve': 'short'},
    'bottom': {'type': 'frock', 'color': '#ffd54a'},
    'shoes': {'color': '#ff8fb1', 'sole': '#d9667f'},
    'gait_T': 0.8, 'gait_A': 24.0,
}

RASEL = {  # 10yo friend, backwards cap, green shirt, mischievous
    'name': 'Rasel', 'label_bn': 'রাসেল', 'voice': None,
    'skin': '#d99a68', 'hair': '#1a110b', 'hair_style': 'cap', 'cap_color': '#d6453d',
    'head_r': (0.25, 0.23, 0.26), 'thigh': 0.27, 'shin': 0.26, 'torso': 0.38,
    'hip_w': 0.09, 'shoulder_w': 0.20, 'torso_r': (0.17, 0.12),
    'arm_upper': 0.21, 'arm_lower': 0.19,
    'top': {'color': '#3aa655', 'sleeve': 'short'},
    'bottom': {'type': 'shorts', 'color': '#5b6b80'},
    'shoes': {'color': '#e9e4d8', 'sole': '#9b2c2c'},
    'gait_T': 0.88, 'gait_A': 25.0,
}

MA = {     # mother, teal saree with gold border, hair bun
    'name': 'Ma', 'label_bn': 'মা', 'voice': 'Sulafat',
    'skin': '#e8ad7e', 'hair': '#16100c', 'hair_style': 'bun',
    'head_r': (0.21, 0.20, 0.235), 'thigh': 0.38, 'shin': 0.37, 'torso': 0.48,
    'hip_w': 0.09, 'shoulder_w': 0.19, 'torso_r': (0.165, 0.12), 'neck': 0.07,
    'arm_upper': 0.25, 'arm_lower': 0.23, 'eye_r': 0.052,
    'top': {'color': '#0f8c84', 'sleeve': 'short'},
    'bottom': {'type': 'saree', 'color': '#14a39a', 'border': '#e8b923'},
    'shoes': {'color': '#b0472f', 'sole': '#6b2a1a'},
    'extras': ('saree_drape',),
    'gait_T': 1.0, 'gait_A': 20.0,
}

RAHIM_DADU = {  # elderly, white beard, glasses, white panjabi, walking stick
    'name': 'RahimDadu', 'label_bn': 'রহিম দাদু', 'voice': None,
    'skin': '#d9a27a', 'hair': '#f4f1ea', 'hair_style': 'bald_white', 'brow': '#e8e4dc',
    'head_r': (0.215, 0.20, 0.235), 'thigh': 0.36, 'shin': 0.36, 'torso': 0.48,
    'hip_w': 0.09, 'shoulder_w': 0.20, 'torso_r': (0.17, 0.125), 'neck': 0.05,
    'arm_upper': 0.25, 'arm_lower': 0.22, 'eye_r': 0.048,
    'top': {'color': '#f5f2e8', 'sleeve': 'long', 'placket': '#c9c2ae'},
    'bottom': {'type': 'panjabi', 'color': '#f5f2e8'},
    'shoes': {'color': '#7a4a24', 'sole': '#4a2a14'},
    'extras': ('glasses', 'beard', 'stick'),
    'stoop': 8.0, 'gait_T': 1.15, 'gait_A': 16.0,
}

KARIM_CHACHA = {  # tea-stall keeper, checked shirt, gamchha, tea cup
    'name': 'KarimChacha', 'label_bn': 'করিম চাচা', 'voice': None,
    'skin': '#c98d5f', 'hair': '#1d1510', 'hair_style': 'short',
    'head_r': (0.225, 0.21, 0.24), 'thigh': 0.37, 'shin': 0.36, 'torso': 0.50,
    'hip_w': 0.10, 'shoulder_w': 0.23, 'torso_r': (0.22, 0.16), 'belly': 0.35,
    'arm_upper': 0.25, 'arm_lower': 0.23, 'eye_r': 0.05,
    'top': {'color': '#4f7fc4', 'check': '#e9eef7', 'sleeve': 'short'},
    'bottom': {'type': 'lungi', 'color': '#2f7d4a', 'check': '#174d2a'},
    'shoes': {'color': '#6b4a2a', 'sole': '#3a2614'},
    'extras': ('gamchha', 'teacup', 'mustache'),
    'gait_T': 1.05, 'gait_A': 19.0,
}

BHULU = {  # brown village dog, red collar
    'name': 'Bhulu', 'label_bn': 'ভুলু', 'voice': None,
    'pal': {'fur': '#a8642a', 'belly': '#ecc791', 'ear': '#6e3b17', 'ear_in': '#6e3b17',
            'iris_in': '#a46a33', 'iris_out': '#3a1d08', 'nose': '#2a2020', 'collar': '#d62828',
            'brow': '#5a2f10', 'pad': '#3a2a22', 'shade': (0.80, 0.64, 0.60)},
    'head_c': (0.0, -0.36, 0.92), 'head_r': (0.30, 0.28, 0.29), 'neck': (0.0, -0.14, 0.66),
    'body_c': (0.0, 0.22, 0.55), 'body_r': (0.25, 0.48, 0.25),
    'muzzle': 'snout', 'snout_c': (0.0, -0.60, 0.82), 'snout_r': (0.13, 0.15, 0.10),
    'eye_x': 0.12, 'eye_z': 0.99, 'eye_r': 0.075, 'eye_inset': 0.35,
    'ears': 'floppy', 'ear_r': (0.075, 0.035, 0.16),
    'ear_bone': ((0.22, -0.34, 1.13), (0.27, -0.34, 0.95)),
    'legs': {'FL': (0.14, -0.10, 0.50, 0.072, 0.064), 'FR': (-0.14, -0.10, 0.50, 0.072, 0.064),
             'BL': (0.15, 0.56, 0.52, 0.092, 0.066), 'BR': (-0.15, 0.56, 0.52, 0.092, 0.066)},
    'knee': 0.26, 'ankle': 0.06, 'paw_r': (0.075, 0.09, 0.05),
    'tail': [(0, 0.66, 0.62), (0, 0.82, 0.72), (0, 0.92, 0.88), (0, 0.95, 1.02)],
    'tail_type': 'wag', 'tail_r': 0.045, 'collar': True, 'collar_r': 0.17,
    'height': 1.25, 'gait': 'walk', 'gait_T': 0.62, 'gait_A': 22.0, 'shadow_r': 0.6,
}

MINI = {   # chubby white rabbit, light red eyes, light pink inner ears — surprise guest only
    'name': 'Mini', 'label_bn': 'মিনি', 'voice': None,
    'pal': {'fur': '#fbfbfb', 'belly': '#ffffff', 'ear': '#fbfbfb', 'ear_in': '#ffc6d3',
            'iris_in': '#ff9aa2', 'iris_out': '#c2304a', 'nose': '#ff8fab',
            'brow': '#d9c9cc', 'pad': '#ffc6d3', 'shade': (0.86, 0.86, 0.94)},
    'head_c': (0.0, -0.20, 0.53), 'head_r': (0.20, 0.18, 0.19), 'neck': (0.0, -0.08, 0.36),
    'body_c': (0.0, 0.08, 0.30), 'body_r': (0.22, 0.27, 0.22),
    'muzzle': 'lobes', 'lobe_x': 0.04, 'lobe_z': 0.47, 'lobe_r': (0.05, 0.04, 0.042),
    'mouth_scale': 0.7, 'mouth_curv': 2.2,
    'eye_x': 0.085, 'eye_z': 0.565, 'eye_r': 0.060, 'eye_inset': 0.3,
    'ears': 'long', 'ear_len': 0.32, 'ear_w': 0.055,
    'ear_bone': ((0.07, -0.19, 0.68), (0.10, -0.18, 0.98)),
    'legs': {'FL': (0.09, -0.12, 0.26, 0.05, 0.045), 'FR': (-0.09, -0.12, 0.26, 0.05, 0.045),
             'BL': (0.13, 0.20, 0.28, 0.08, 0.05), 'BR': (-0.13, 0.20, 0.28, 0.08, 0.05)},
    'knee': 0.14, 'ankle': 0.04, 'paw_r': (0.05, 0.065, 0.035), 'hind_paw_r': (0.06, 0.11, 0.035),
    'tail': [(0, 0.30, 0.30), (0, 0.33, 0.31), (0, 0.35, 0.32), (0, 0.36, 0.33)],
    'tail_type': 'puff', 'tail_r': 0.075,
    'height': 0.98, 'gait': 'hop', 'gait_T': 0.45, 'gait_A': 18.0, 'shadow_r': 0.42,
}
