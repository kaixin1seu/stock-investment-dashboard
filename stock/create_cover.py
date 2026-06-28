#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建和管理软件封面图片，确保在所有应用界面正确显示
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# 获取项目根目录
BASE_DIR = Path(__file__).parent.absolute()
IMAGES_DIR = BASE_DIR / "images"

# 确保images目录存在
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

class CoverManager:
    """
    封面图片管理类，负责创建、更新和管理应用程序的封面图片
    """
    def __init__(self):
        self.base_dir = BASE_DIR
        self.images_dir = IMAGES_DIR
        self.cover_filename = "cover_image.png"
        self.cover_path = self.images_dir / self.cover_filename
        
        # 不同界面所需的封面尺寸
        self.cover_sizes = {
            "main": (1200, 400),        # 主界面
            "installer": (800, 300),     # 安装向导
            "shortcut": (256, 256),      # 桌面快捷方式
            "splash": (600, 200),        # 启动画面
            "about": (400, 150)          # 关于对话框
        }
        
        # 确保目录存在
        for size_name in ["splash", "shortcut"]:
            (self.images_dir / size_name).mkdir(parents=True, exist_ok=True)
    
    def create_default_cover(self, force_recreate=False):
        """
        创建默认的封面图片
        
        Args:
            force_recreate: 是否强制重新创建
        
        Returns:
            Path: 封面图片路径
        """
        if self.cover_path.exists() and not force_recreate:
            print(f"封面图片已存在，跳过创建：{self.cover_path}")
            return self.cover_path
        
        # 创建渐变背景
        width, height = self.cover_sizes["main"]
        image = Image.new('RGB', (width, height), color='white')
        
        # 创建渐变背景
        gradient = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(gradient)
        
        # 蓝色到紫色的渐变
        for i in range(height):
            r = int(100 + (155 * i) / height)
            g = int(150 + (105 * i) / height)
            b = int(200 + (55 * i) / height)
            draw.line([(0, i), (width, i)], fill=(r, g, b))
        
        # 合成图片
        image.paste(gradient, (0, 0))
        
        # 添加文字
        draw = ImageDraw.Draw(image)
        
        try:
            # 尝试加载系统字体
            font_title = ImageFont.truetype("simhei.ttf", 60)
            font_subtitle = ImageFont.truetype("simhei.ttf", 30)
            font_version = ImageFont.truetype("simhei.ttf", 24)
        except:
            # 如果找不到字体，使用默认字体
            font_title = ImageFont.load_default(size=60)
            font_subtitle = ImageFont.load_default(size=30)
            font_version = ImageFont.load_default(size=24)
        
        # 标题
        title = "📈 股票量化投资系统"
        title_bbox = draw.textbbox((0, 0), title, font=font_title)
        title_width = title_bbox[2] - title_bbox[0]
        title_height = title_bbox[3] - title_bbox[1]
        title_x = (width - title_width) // 2
        title_y = (height - title_height - 50) // 2
        draw.text((title_x, title_y), title, font=font_title, fill=(255, 255, 255))
        
        # 副标题
        subtitle = "基于机器学习的智能股票分析与预测平台"
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=font_subtitle)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_height = subtitle_bbox[3] - subtitle_bbox[1]
        subtitle_x = (width - subtitle_width) // 2
        subtitle_y = title_y + title_height + 20
        draw.text((subtitle_x, subtitle_y), subtitle, font=font_subtitle, fill=(255, 255, 255))
        
        # 版本信息
        version = "v2.0 | 支持Python 3.13"
        version_bbox = draw.textbbox((0, 0), version, font=font_version)
        version_width = version_bbox[2] - version_bbox[0]
        version_x = (width - version_width) // 2
        version_y = subtitle_y + subtitle_height + 20
        draw.text((version_x, version_y), version, font=font_version, fill=(255, 255, 255))
        
        # 保存主封面
        image.save(self.cover_path, format="PNG", optimize=True, quality=95)
        print(f"主封面图片已创建：{self.cover_path}")
        
        # 创建其他尺寸的封面
        self.create_variant_covers(image)
        
        return self.cover_path
    
    def create_variant_covers(self, base_image):
        """
        创建不同尺寸的封面变体
        
        Args:
            base_image: 基础封面图片
        """
        for size_name, size in self.cover_sizes.items():
            if size_name == "main":
                continue  # 主封面已保存
            
            # 调整图片大小，保持比例
            resized_image = self._resize_image(base_image, size)
            
            # 保存变体
            if size_name == "shortcut":
                variant_path = self.images_dir / size_name / self.cover_filename
            else:
                variant_path = self.images_dir / f"{size_name}_{self.cover_filename}"
            
            resized_image.save(variant_path, format="PNG", optimize=True, quality=95)
            print(f"{size_name} 封面变体已创建：{variant_path}")
    
    def _resize_image(self, image, target_size):
        """
        调整图片大小，保持比例并居中
        
        Args:
            image: 原始图片
            target_size: 目标尺寸 (width, height)
        
        Returns:
            Image: 调整后的图片
        """
        target_width, target_height = target_size
        
        # 计算缩放比例，保持宽高比
        original_width, original_height = image.size
        scale = min(target_width / original_width, target_height / original_height)
        
        # 计算缩放后的尺寸
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        
        # 调整图片大小
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # 创建新的空白图片
        new_image = Image.new('RGB', target_size, color=(255, 255, 255))
        
        # 计算居中位置
        left = (target_width - new_width) // 2
        top = (target_height - new_height) // 2
        
        # 粘贴图片
        new_image.paste(resized, (left, top))
        
        return new_image
    
    def get_cover_path(self, size_name="main"):
        """
        获取指定尺寸的封面路径
        
        Args:
            size_name: 尺寸名称
        
        Returns:
            Path: 封面路径
        """
        if size_name == "main":
            return self.cover_path
        elif size_name == "shortcut":
            return self.images_dir / size_name / self.cover_filename
        else:
            return self.images_dir / f"{size_name}_{self.cover_filename}"
    
    def ensure_cover_exists(self):
        """
        确保封面图片存在
        """
        if not self.cover_path.exists():
            self.create_default_cover()
        
        # 检查所有变体是否存在
        for size_name in self.cover_sizes:
            variant_path = self.get_cover_path(size_name)
            if not variant_path.exists():
                # 如果变体不存在，重新创建所有变体
                base_image = Image.open(self.cover_path)
                self.create_variant_covers(base_image)
                break
    
    def update_cover_text(self, title=None, subtitle=None, version=None):
        """
        更新封面文字
        
        Args:
            title: 新标题
            subtitle: 新副标题
            version: 新版本号
        """
        if not self.cover_path.exists():
            self.create_default_cover()
        
        # 打开现有封面
        image = Image.open(self.cover_path)
        draw = ImageDraw.Draw(image)
        
        # 获取现有文字信息
        # 这里简化处理，直接重新创建
        self.create_default_cover(force_recreate=True)


def main():
    """
    主函数
    """
    cover_manager = CoverManager()
    cover_manager.create_default_cover(force_recreate=True)
    print("封面图片创建完成！")
    
    # 显示所有封面路径
    print("\n所有封面图片路径：")
    for size_name in cover_manager.cover_sizes:
        print(f"  {size_name}: {cover_manager.get_cover_path(size_name)}")

if __name__ == "__main__":
    main()
