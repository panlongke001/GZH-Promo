#!/usr/bin/env python3
"""
一键执行全部流程：搜集图片 → 生成3D图 → 排版HTML

运行方式: python run_all.py [step]
  step=1  仅搜集图片
  step=2  仅生成图片
  step=3  仅排版HTML
  无参数   执行全部步骤
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    if step == 0 or step == 1:
        print("\n" + "🔬" * 30)
        print("STEP 1: 搜集化工工艺流程图片")
        print("🔬" * 30)
        from step1_collect_images import main as step1
        step1()

    if step == 0 or step == 2:
        print("\n" + "🎨" * 30)
        print("STEP 2: 批量生成工业灰写实3D图片")
        print("🎨" * 30)
        from step2_generate_images import main as step2
        step2()

    if step == 0 or step == 3:
        print("\n" + "📝" * 30)
        print("STEP 3: 生成微信公众号HTML文章")
        print("📝" * 30)
        from step3_create_html import main as step3
        step3()

    print("\n✅ 全部完成!")


if __name__ == "__main__":
    main()
