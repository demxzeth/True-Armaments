"""
True Armaments - Generate 3 smooth, clean, Vanilla-faithful 1024x1024 PBR metal texture sets
(ta_metal_steel, ta_metal_iron, ta_metal_bronze) calibrated directly to match Native Bannerlord
guards/pommels in the smithy & inventory (smooth satin finish, no harsh streaks, no rust tint).
"""
import os
import shutil
import numpy as np
from PIL import Image

ROOT = r"Y:\True Armaments"
OUT_REPO = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources", "weapons")
OUT_GAME = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\TrueArmaments\AssetSources\weapons"

SIZE = 1024


def tileable_noise(seed, freq_x, freq_y, size=SIZE):
    """Smooth periodic 2D value noise via FFT low-pass filter (100% seamless tileable)."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((size, size))
    F = np.fft.fft2(white)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.fftfreq(size)[None, :] * size
    dist = np.sqrt((fx / freq_x) ** 2 + (fy / freq_y) ** 2)
    filt = np.exp(-0.5 * (dist ** 2))
    smooth = np.fft.ifft2(F * filt).real
    smooth -= smooth.mean()
    std = smooth.std() + 1e-8
    return smooth / std


def make_normal_from_height(h, strength=0.05):
    """Compute subtle tangent-space normal map matching smooth vanilla Bannerlord metal."""
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nz = np.ones_like(h)
    nx = -gx
    ny = -gy
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv
    ny *= inv
    nz *= inv
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def generate_metal_set(name, base_rgb, diff_var, spec_r, gloss_g, ao_b, bump_str, seed_base):
    # Subtle, isotropic forged patina — NO harsh vertical stripes or wood-bark grooves
    n_broad = tileable_noise(seed_base + 1, 6, 6)      # very gentle broad tonal shading
    n_med   = tileable_noise(seed_base + 2, 22, 22)    # soft forged micro-clouds
    n_fine  = tileable_noise(seed_base + 3, 72, 72)    # delicate satin metal grain

    height = 0.50 * n_broad + 0.35 * n_med + 0.15 * n_fine

    # Diffuse (_d): clean, uniform cold steel / forged iron / bronze matching Native guards
    d_mod = 1.0 + diff_var * (0.55 * n_broad + 0.35 * n_med + 0.10 * n_fine)
    diff = np.empty((SIZE, SIZE, 3), dtype=np.float32)
    for c in range(3):
        diff[:, :, c] = base_rgb[c] * d_mod
    diff_u8 = np.clip(diff, 0, 255).astype(np.uint8)

    # Normal (_n): almost flat smooth steel (prevents harsh light-catching ridges)
    norm_u8 = make_normal_from_height(height, strength=bump_str)

    # Specular (_s): calm Bannerlord satin sheen (no blown-out white glare in smithy)
    r_ch = np.clip(spec_r + 5.0 * (0.6 * n_broad + 0.4 * n_med), 0, 255)
    g_ch = np.clip(gloss_g + 6.0 * (0.6 * n_broad + 0.4 * n_med), 0, 255)
    b_ch = np.clip(ao_b + 4.0 * n_broad, 0, 255)
    spec_u8 = np.stack([r_ch, g_ch, b_ch], axis=-1).astype(np.uint8)

    os.makedirs(OUT_REPO, exist_ok=True)
    os.makedirs(OUT_GAME, exist_ok=True)
    for suf, arr in [("d", diff_u8), ("n", norm_u8), ("s", spec_u8)]:
        fname = f"{name}_{suf}.png"
        p_repo = os.path.join(OUT_REPO, fname)
        Image.fromarray(arr, mode="RGB").save(p_repo)
        shutil.copy2(p_repo, os.path.join(OUT_GAME, fname))
    print(f"[OK] Generated smooth vanilla {name}_{{d,n,s}}.png -> repo & game AssetSources/weapons")


def main():
    # 1. Clean satin Bannerlord weapon steel (cold steel-blue tint, matches Native guards & armor)
    generate_metal_set(
        "ta_metal_steel",
        base_rgb=(148.0, 154.0, 164.0),
        diff_var=0.028,
        spec_r=150.0,
        gloss_g=142.0,
        ao_b=228.0,
        bump_str=0.04,
        seed_base=110,
    )
    # 2. Cool forged dark iron (distinctly cool grey-blue so torchlight never makes it look rusty)
    generate_metal_set(
        "ta_metal_iron",
        base_rgb=(104.0, 111.0, 121.0),
        diff_var=0.032,
        spec_r=132.0,
        gloss_g=126.0,
        ao_b=220.0,
        bump_str=0.055,
        seed_base=210,
    )
    # 3. Clean satin antique bronze (kilij & shamshir guards/pommels)
    generate_metal_set(
        "ta_metal_bronze",
        base_rgb=(168.0, 138.0, 84.0),
        diff_var=0.030,
        spec_r=156.0,
        gloss_g=146.0,
        ao_b=226.0,
        bump_str=0.04,
        seed_base=310,
    )


if __name__ == "__main__":
    main()
