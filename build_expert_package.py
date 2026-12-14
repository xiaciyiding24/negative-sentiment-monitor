"""
打包脚本 - 构建 WorkBuddy 专家包
"""
import os
import json
import zipfile
import struct
import zlib
import shutil
from pathlib import Path
from datetime import datetime


def _clean_build_artifacts(source_path: Path):
    """打包前自动清理缓存和运行时产物，防止目录层级超限"""
    # 清理目录级产物
    for pattern in ["__pycache__", ".pytest_cache", ".mypy_cache"]:
        for d in source_path.rglob(pattern):
            shutil.rmtree(d, ignore_errors=True)
    # 清理 .pyc 文件
    for pyc in source_path.rglob("*.pyc"):
        pyc.unlink(missing_ok=True)
    # 清理运行时数据文件（打包时排除 data/ 整个目录）
    runtime_files = [
        "data/monitor.db", "data/monitors.json",
        "data/schedule_config.json", "data/kb_config.json",
        "data/search_cache.json", "data/circuit_breaker.json",
    ]
    for f in runtime_files:
        p = source_path / f
        if p.exists():
            p.unlink()


def generate_avatar(output_path: str, size: int = 512):
    """程序化生成头像(512×512 PNG)
    
    使用纯标准库生成简单图标:盾牌 + 眼睛
    """
    # PNG 文件头
    signature = b'\x89PNG\r\n\x1a\n'
    
    # IHDR 块
    width = size
    height = size
    bit_depth = 8
    color_type = 6  # RGBA
    compression = 0
    filter_method = 0
    interlace = 0
    
    ihdr_data = struct.pack('>IIBBBBB', width, height, bit_depth, color_type,
                           compression, filter_method, interlace)
    ihdr_crc = zlib.crc32(b'IHDR' + ihdr_data)
    ihdr = struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)
    
    # IDAT 块(图像数据)
    # 生成简单图案:蓝色盾牌 + 白色眼睛
    raw_data = bytearray()
    
    center_x = size // 2
    center_y = size // 2
    shield_radius = size // 3
    eye_radius = size // 8
    
    for y in range(height):
        raw_data.append(0)  # Filter type: None
        for x in range(width):
            # 计算到中心的距离
            dx = x - center_x
            dy = y - center_y
            dist = (dx * dx + dy * dy) ** 0.5
            
            # 盾牌形状(圆形)
            if dist < shield_radius:
                # 眼睛位置
                eye_dx = abs(dx) - shield_radius // 3
                eye_dy = dy + shield_radius // 4
                eye_dist = (eye_dx * eye_dx + eye_dy * eye_dy) ** 0.5
                
                if eye_dist < eye_radius:
                    # 白色眼睛
                    raw_data.extend([255, 255, 255, 255])
                else:
                    # 蓝色盾牌
                    raw_data.extend([41, 128, 185, 255])
            else:
                # 透明背景
                raw_data.extend([0, 0, 0, 0])
    
    # 压缩数据
    compressed = zlib.compress(bytes(raw_data))
    idat_crc = zlib.crc32(b'IDAT' + compressed)
    idat = struct.pack('>I', len(compressed)) + b'IDAT' + compressed + struct.pack('>I', idat_crc)
    
    # IEND 块
    iend_crc = zlib.crc32(b'IEND')
    iend = struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)
    
    # 写入文件
    png_data = signature + ihdr + idat + iend
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'wb') as f:
        f.write(png_data)
    
    print(f"[成功] 头像已生成: {output_path} ({len(png_data)} 字节)")


def build_expert_package(source_dir: str, output_dir: str):
    """构建专家包
    
    Args:
        source_dir: 源目录
        output_dir: 输出目录
    """
    source_path = Path(source_dir)
    output_path = Path(output_dir)
    
    # 读取 plugin.json
    plugin_path = source_path / ".codebuddy-plugin" / "plugin.json"
    with open(plugin_path, 'r', encoding='utf-8') as f:
        plugin = json.load(f)
    
    package_name = plugin["name"]
    version = plugin["version"]
    
    # 注意: WorkBuddy 平台禁止上传二进制文件，头像由平台自动生成
    # 不再生成或打包 avatars/expert.png
    
    # 创建输出目录
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 构建 zip 文件
    zip_filename = f"{package_name}-expert-{version}.zip"
    zip_path = output_path / zip_filename
    
    print(f"[信息] 开始打包: {zip_filename}")

    # 打包前自动清理缓存和运行时产物
    _clean_build_artifacts(source_path)

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # 遍历源目录
        for root, dirs, files in os.walk(source_path):
            # 排除运行时产物目录
            dirs[:] = [d for d in dirs if d not in [
                '__pycache__', '.pytest_cache', '.git',
                'data', 'knowledge_base'  # 运行时产物
            ]]
            
            for file in files:
                # 排除临时文件和二进制文件
                if file.endswith(('.pyc', '.pyo', '.pyd', '.DS_Store', '.png', '.jpg', '.jpeg', '.gif', '.ico')):
                    continue
                
                file_path = Path(root) / file
                relative_path = file_path.relative_to(source_path)
                
                # 构建 zip 内路径(单一顶层目录)
                arcname = f"{package_name}/{relative_path}"
                
                # 添加文件
                zf.write(file_path, arcname)
                print(f"  + {relative_path}")
    
    # 验证 zip 包
    print(f"[信息] 验证 zip 包...")
    with zipfile.ZipFile(zip_path, 'r') as zf:
        # 检查单一顶层目录
        top_dirs = set()
        for name in zf.namelist():
            parts = name.split('/')
            if len(parts) > 1:
                top_dirs.add(parts[0])
        
        if len(top_dirs) != 1:
            raise ValueError(f"zip 包包含多个顶层目录: {top_dirs}")
        
        if package_name not in top_dirs:
            raise ValueError(f"zip 包顶层目录名称错误: {top_dirs}, 期望: {package_name}")
        
        # 检查必需文件
        required_files = [
            f"{package_name}/.codebuddy-plugin/plugin.json",
            f"{package_name}/SKILL.md",
            f"{package_name}/README.md",
            f"{package_name}/agents/negative-sentiment-monitor.md"
        ]
        
        for required_file in required_files:
            if required_file not in zf.namelist():
                raise ValueError(f"zip 包缺少必需文件: {required_file}")
        
        # 检查目录层级
        for name in zf.namelist():
            parts = name.split('/')
            # 严格限制: 顶层目录/二级目录/文件 (深度 3)
            if len(parts) > 3:
                raise ValueError(f"目录层级超限: {name} (深度 {len(parts)}, 最大允许 3)")
    
    # 统计信息
    file_count = len(zf.namelist())
    file_size = zip_path.stat().st_size
    
    print(f"[成功] 打包完成: {zip_path}")
    print(f"  - 文件数量: {file_count}")
    print(f"  - 文件大小: {file_size:,} 字节 ({file_size / 1024:.1f} KB)")
    
    return str(zip_path)


if __name__ == '__main__':
    import sys
    
    # 获取脚本所在目录
    script_dir = Path(__file__).parent
    source_dir = script_dir
    output_dir = script_dir.parent
    
    # 构建专家包
    zip_path = build_expert_package(source_dir, output_dir)
    
    print(f"\n[完成] 专家包已生成: {zip_path}")
