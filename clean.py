"""
打包前清理脚本 - 删除缓存目录与运行时产物（ Skill 包上传拦截二进制/缓存文件）

用法：python clean.py
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 目录级清理
SHUTIL_DIRS = [
    ".pytest_cache",
    "scripts/__pycache__",
    "tests/__pycache__",
    "data/archives/screenshots",  # 运行时截图产物目录（空则移除）
]

# 文件级清理（运行时生成物）
FILE_PATTERNS = [
    "data/monitor.db",
    "data/monitors.json",
    "data/schedule_config.json",
    "data/kb_config.json",
    "data/search_cache.json",
    "data/circuit_breaker.json",
]


def main() -> int:
    removed = []
    for rel in SHUTIL_DIRS:
        p = ROOT / rel
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)
            removed.append(rel)
    for pattern in FILE_PATTERNS:
        p = ROOT / pattern
        if p.exists():
            p.unlink()
            removed.append(pattern)
    # 兜底：rglob 全树扫一遍 __pycache__（含未来新增的深层目录）
    for pyc_dir in ROOT.rglob("__pycache__"):
        shutil.rmtree(pyc_dir, ignore_errors=True)
        removed.append(str(pyc_dir.relative_to(ROOT)))
    for pyc in ROOT.rglob("*.pyc"):
        pyc.unlink(missing_ok=True)
        removed.append(str(pyc.relative_to(ROOT)))

    print(f"清理完成，共 {len(removed)} 项：")
    for r in removed:
        print(f"  - {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
