"""
测试运行入口 - 统一跑法，避免 pytest 直跑生成 __pycache__/conftest 缓存

用法：
    py -3.11 runtests.py            # 全量
    py -3.11 runtests.py tests/test_cli.py -q   # 指定文件
"""
import sys

# 阻止生成 .pyc 缓存（含 pytest 导入链）
sys.dont_write_bytecode = True

from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
TESTS = ROOT / "tests"

# 供测试与被测模块共同使用的导入根
for p in (str(SCRIPTS), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)


def main(argv):
    import pytest
    args = argv[1:] if len(argv) > 1 else []
    if not args:
        args = [str(TESTS), "-q"]
    raise SystemExit(pytest.main(args))


if __name__ == "__main__":
    main(sys.argv)
