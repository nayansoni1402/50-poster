import photoshopapi as psapi
import numpy as np
import os
from skimage import filters, morphology, util

# --- PRO GENERATOR UTILS ---

def apply_handdrawn_wobble(mask, amplitude=5, frequency=0.01):
    h, w = mask.shape
    y, x = np.indices((h, w))
    
    # Simulate hand tremors using sine/noise warping
    # Perlin-like noise would be better, but we'll use sum of sines for speed/simplicity
    noise_x = amplitude * np.sin(y * frequency) + amplitude * 0.5 * np.sin(y * frequency * 2.5)
    noise_y = amplitude * np.sin(x * frequency) + amplitude * 0.5 * np.sin(x * frequency * 3.1)
    
    new_x = np.clip(x + noise_x, 0, w - 1).astype(int)
    new_y = np.clip(y + noise_y, 0, h - 1).astype(int)
    
    return mask[new_y, new_x]

def generate_line_art(color_mask, thickness=3):
    # Extract edges to create a "hand-inked" line art layer
    edges = filters.sobel(color_mask.astype(float))
    edges = (edges > 0.05).astype(np.uint8) * 255
    # Thicken lines slightly
    if thickness > 1:
        edges = (morphology.dilation(edges, morphology.disk(thickness//2)) > 0).astype(np.uint8) * 255
    return edges

def add_organic_texture(channel, intensity=20):
    noise = np.random.normal(0, intensity, channel.shape).astype(np.int16)
    return np.clip(channel.astype(np.int16) + noise, 0, 255).astype(np.uint8)

def create_pro_psd(filename, width, height, color_info, shape_func):
    doc = psapi.LayeredFile_8bit(psapi.enum.ColorMode.rgb, width, height)
    
    # 4. Background Layer
    bg_color = color_info.get('bg', (240, 240, 230))
    bg_r = np.full((height, width), bg_color[0], dtype=np.uint8)
    bg_g = np.full((height, width), bg_color[1], dtype=np.uint8)
    bg_b = np.full((height, width), bg_color[2], dtype=np.uint8)
    bg_a = np.full((height, width), 255, dtype=np.uint8)
    doc.add_layer(psapi.ImageLayer_8bit(np.stack([bg_r, bg_g, bg_b, bg_a]), "Background/Canvas", width=width, height=height))

    # Calculate Shape Mask (Base)
    base_mask = shape_func(width, height)
    base_mask = apply_handdrawn_wobble(base_mask, amplitude=8, frequency=0.015)
    
    # 3. Color Base Layer
    fill_color = color_info.get('fill', (200, 50, 50))
    r = np.full((height, width), fill_color[0], dtype=np.uint8)
    g = np.full((height, width), fill_color[1], dtype=np.uint8)
    b = np.full((height, width), fill_color[2], dtype=np.uint8)
    # Apply gouache-like texture to color
    r = add_organic_texture(r, 15)
    g = add_organic_texture(g, 15)
    b = add_organic_texture(b, 15)
    doc.add_layer(psapi.ImageLayer_8bit(np.stack([r, g, b, base_mask]), "Color Base", width=width, height=height))

    # 2. Detail/Line Art (Charcoal style)
    line_mask = generate_line_art(base_mask, thickness=4)
    line_color = color_info.get('line', (20, 20, 20))
    lr = np.full((height, width), line_color[0], dtype=np.uint8)
    lg = np.full((height, width), line_color[1], dtype=np.uint8)
    lb = np.full((height, width), line_color[2], dtype=np.uint8)
    doc.add_layer(psapi.ImageLayer_8bit(np.stack([lr, lg, lb, line_mask]), "Detail/Line Art", width=width, height=height))

    # 1. Grain Overlay (Top)
    grain = np.random.randint(120, 135, (height, width), dtype=np.uint8)
    # Soft grain using a neutral gray with variable alpha to simulate "Soft Light"
    ga = np.random.randint(10, 25, (height, width), dtype=np.uint8) 
    doc.add_layer(psapi.ImageLayer_8bit(np.stack([grain, grain, grain, ga]), "Grain Overlay", width=width, height=height))

    doc.write(filename)
    print(f"Created {filename}")

# --- SHAPE FUNCTIONS ---

def shape_daisy(w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    y, x = np.ogrid[:h, :w]
    cx, cy = w//2, h//2
    dist = np.sqrt((x-cx)**2 + (y-cy)**2)
    angle = np.arctan2(y-cy, x-cx)
    # Organic petals
    petals = 280 + 140 * np.sin(8 * angle + 0.5 * np.cos(12 * angle))
    mask[dist < petals] = 255
    return mask

def shape_ghost(w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    y, x = np.ogrid[:h, :w]
    cx, cy = w//2, h//2
    # Elongated body with wavy bottom
    body = (x-cx)**2 / 200**2 + (y-cy)**2 / 300**2
    wavy_bottom = 1.0 + 0.05 * np.sin(x * 0.05)
    mask[body < wavy_bottom] = 255
    return mask

def shape_mug(w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    cx, cy = w//2, h//2
    # Mug body (rounded rectangle)
    y, x = np.ogrid[:h, :w]
    body = (np.abs(x-cx) < 160) & (np.abs(y-cy) < 220)
    # Cut corners
    mask[body] = 255
    return mask

def shape_leaf(w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    y, x = np.ogrid[:h, :w]
    cx, cy = w//2, h//2
    # Pointed leaf shape
    dist_x = (x-cx)
    dist_y = (y-cy)
    leaf = (dist_x**2 / 180**2 + dist_y**2 / 350**2)
    # Taper top
    taper = 1.0 - 0.5 * (dist_y / 350)
    mask[leaf < taper] = 255
    return mask

def shape_star(w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    y, x = np.ogrid[:h, :w]
    cx, cy = w//2, h//2
    dx = np.abs(x-cx)
    dy = np.abs(y-cy)
    # 4-point star with curved edges
    star = (dx**0.5 + dy**0.5)
    mask[star < 22] = 255
    return mask

def main():
    output_dir = "Source_PSDs"
    
    # Task 001
    create_pro_psd(
        os.path.join(output_dir, "Asset_001_TexturedDaisy.psd"), 2048, 1024,
        {'bg': (139, 115, 85), 'fill': (255, 255, 255), 'line': (30, 30, 30)},
        shape_daisy
    )

    # Task 002
    create_pro_psd(
        os.path.join(output_dir, "Asset_002_SketchyGhost.psd"), 2048, 1024,
        {'bg': (30, 30, 30), 'fill': (200, 230, 255), 'line': (0, 0, 0)},
        shape_ghost
    )

    # Task 003
    create_pro_psd(
        os.path.join(output_dir, "Asset_003_HanddrawnMug.psd"), 2048, 1024,
        {'bg': (245, 245, 220), 'fill': (204, 78, 92), 'line': (50, 20, 20)},
        shape_mug
    )

    # Task 004
    create_pro_psd(
        os.path.join(output_dir, "Asset_004_OrganicLeaf.psd"), 2048, 1024,
        {'bg': (255, 253, 208), 'fill': (34, 139, 34), 'line': (10, 40, 10)},
        shape_leaf
    )

    # Task 005
    create_pro_psd(
        os.path.join(output_dir, "Asset_005_PaintedStar.psd"), 2048, 1024,
        {'bg': (10, 10, 60), 'fill': (255, 255, 100), 'line': (255, 255, 200)},
        shape_star
    )

if __name__ == "__main__":
    main()
