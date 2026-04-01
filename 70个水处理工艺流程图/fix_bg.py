#!/usr/bin/env python3
"""
将原图/中背景非白色的 GIF 文件背景改为白色
策略：将左上角像素所对应的调色板颜色改为白色 (255, 255, 255)
输出覆盖原文件（原文件已是问题文件，可以直接替换）
"""
from PIL import Image
import os

RAW_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "原图")

def fix_gif_background(path):
    img = Image.open(path)
    if img.mode != 'P':
        print(f"  跳过（非调色板模式）: {os.path.basename(path)}")
        return False

    palette = img.getpalette()
    bg_idx = img.getpixel((0, 0))
    r, g, b = palette[bg_idx*3], palette[bg_idx*3+1], palette[bg_idx*3+2]

    # 已经是白色，跳过
    if r > 240 and g > 240 and b > 240:
        return False

    print(f"  修复: {os.path.basename(path)}  ({r},{g},{b}) -> 白色", flush=True)

    # 将调色板中背景色改为白色
    palette[bg_idx*3]   = 255
    palette[bg_idx*3+1] = 255
    palette[bg_idx*3+2] = 255
    img.putpalette(palette)

    img.save(path)
    return True


def main():
    files = sorted([f for f in os.listdir(RAW_DIR) if f.lower().endswith('.gif')])
    fixed = 0
    for f in files:
        path = os.path.join(RAW_DIR, f)
        if fix_gif_background(path):
            fixed += 1
    print(f"\n完成：修复 {fixed} 张原图背景")


if __name__ == "__main__":
    main()
