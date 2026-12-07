import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

os.makedirs("badges", exist_ok=True)

def draw_starburst_mask(size, num_points=24, inner_ratio=0.85):
    """Generates the exact 24-tooth starburst shape."""
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    center = (size // 2, size // 2)
    radius = size * 0.46
    
    points = []
    for i in range(num_points * 2):
        r = radius if i % 2 == 0 else radius * inner_ratio
        angle = (i * math.pi / num_points) - (math.pi / 2)
        x = center[0] + r * math.cos(angle)
        y = center[1] + r * math.sin(angle)
        points.append((x, y))
        
    draw.polygon(points, fill=255)
    return mask

def generate_cloudy_badge(filename, colors, check_color):
    size = 1024 # High resolution
    center = size // 2
    
    # 1. Create the Starburst Mask
    mask = draw_starburst_mask(size)

    # 2. Create the Cloudy Shaded Background
    bg = Image.new("RGBA", (size, size), colors[0]) # Base dark color
    draw = ImageDraw.Draw(bg)
    
    # Draw Medium shades
    for _ in range(10):
        x = random.randint(50, size - 50)
        y = random.randint(50, size - 50)
        r = random.randint(250, 550)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=colors[1])
        
    # Draw Bright highlights (makes it look 3D and soft)
    for _ in range(8):
        x = random.randint(100, size - 100)
        y = random.randint(100, size - 100)
        r = random.randint(150, 400)
        draw.ellipse([x-r, y-r, x+r, y+r], fill=colors[2])
        
    # Apply a massive blur to mix the shades perfectly
    bg = bg.filter(ImageFilter.GaussianBlur(130))

    # 3. Apply the Mask
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(bg, (0, 0), mask)

    # 4. Add Inner Shadow for Volume (Soft 3D effect)
    inner_shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    is_draw = ImageDraw.Draw(inner_shadow)
    # Draw a slightly smaller starburst mask, shifted down
    is_mask = draw_starburst_mask(size)
    is_mask = is_mask.filter(ImageFilter.MinFilter(21)) # Shrink it
    inner_shadow.paste((0, 0, 0, 150), (0, 15), is_mask)
    inner_shadow = inner_shadow.filter(ImageFilter.GaussianBlur(15))
    
    # Only apply inner shadow inside the main mask
    is_masked = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    is_masked.paste(inner_shadow, (0, 0), mask)
    canvas = Image.alpha_composite(canvas, is_masked)

    # 5. Outer Drop Shadow
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow_mask = mask.filter(ImageFilter.GaussianBlur(12))
    shadow.paste((0, 0, 0, 100), (0, 10), shadow_mask)
    
    final_canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    final_canvas = Image.alpha_composite(final_canvas, shadow)
    final_canvas = Image.alpha_composite(final_canvas, canvas)

    # 6. Draw Sharp Checkmark
    check_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c_draw = ImageDraw.Draw(check_layer)
    
    start = (center - 130, center + 30)
    mid = (center - 20, center + 140)
    end = (center + 170, center - 120)
    points = [start, mid, end]

    c_draw.line(points, fill=check_color, width=55, joint="curve")
    final_canvas = Image.alpha_composite(final_canvas, check_layer)

    # 7. Downscale for perfect smooth edges
    final_img = final_canvas.resize((256, 256), Image.Resampling.LANCZOS)
    final_img.save(f"badges/{filename}", "PNG")
    print(f"✅ Created: {filename}")

# ==========================================
# 🎨 GENERATE 20 CLOUDY BADGES (3 Colors each)
# ==========================================
print("Generating 20 Cloudy Badges...")

# 1-5: Exact colors from your images
generate_cloudy_badge("cloud_01_silver.png", [(30, 30, 35, 255), (100, 110, 130, 255), (180, 190, 210, 255)], (0, 0, 0, 255))
generate_cloudy_badge("cloud_02_orange.png", [(80, 30, 0, 255), (200, 90, 20, 255), (255, 170, 80, 255)], (0, 0, 0, 255))
generate_cloudy_badge("cloud_03_blue.png", [(20, 20, 80, 255), (60, 70, 200, 255), (140, 160, 255, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_04_toxic.png", [(10, 40, 0, 255), (80, 180, 20, 255), (180, 255, 80, 255)], (0, 0, 0, 255))
generate_cloudy_badge("cloud_05_cyan.png", [(0, 50, 70, 255), (0, 150, 160, 255), (100, 240, 255, 255)], (0, 0, 0, 255))

# 6-10: Galaxy & Deep Space
generate_cloudy_badge("cloud_06_galaxy.png", [(10, 5, 20, 255), (80, 20, 150, 255), (0, 180, 255, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_07_nebula.png", [(15, 0, 10, 255), (150, 0, 100, 255), (255, 50, 200, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_08_magma.png", [(30, 0, 0, 255), (150, 20, 0, 255), (255, 100, 0, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_09_emerald.png", [(0, 20, 10, 255), (0, 100, 50, 255), (0, 220, 120, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_10_void.png", [(0, 0, 0, 255), (30, 30, 40, 255), (80, 80, 100, 255)], (255, 255, 255, 255))

# 11-15: Cool Mixed Colors
generate_cloudy_badge("cloud_11_cyberpunk.png", [(20, 0, 40, 255), (200, 0, 150, 255), (0, 255, 255, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_12_ocean.png", [(0, 20, 50, 255), (0, 80, 160, 255), (0, 200, 255, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_13_royal.png", [(20, 0, 40, 255), (90, 0, 160, 255), (200, 50, 255, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_14_sunset.png", [(60, 0, 40, 255), (200, 50, 50, 255), (255, 180, 50, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_15_aurora.png", [(0, 30, 20, 255), (0, 150, 100, 255), (100, 255, 150, 255)], (0, 0, 0, 255))

# 16-20: Metallic, Ice, and Earth
generate_cloudy_badge("cloud_16_gold.png", [(50, 30, 0, 255), (160, 120, 0, 255), (255, 215, 0, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_17_rose_gold.png", [(60, 20, 20, 255), (180, 80, 80, 255), (255, 180, 180, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_18_frost.png", [(30, 60, 90, 255), (100, 160, 200, 255), (200, 240, 255, 255)], (0, 0, 0, 255))
generate_cloudy_badge("cloud_19_steel.png", [(20, 20, 20, 255), (80, 80, 80, 255), (160, 160, 160, 255)], (255, 255, 255, 255))
generate_cloudy_badge("cloud_20_earth.png", [(30, 20, 10, 255), (100, 80, 40, 255), (180, 150, 100, 255)], (255, 255, 255, 255))

print("All 20 cloudy badges generated successfully!")