"""本工具只在独立运行目录的两个同级子目录间做跳转试验。"""
import os, stat
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def 临时越界链接(源: Path, 目标: Path):
    范围 = Path(__file__).resolve().parent / "独立运行"
    if 源 == 目标 or 源.parent != 目标.parent or not 源.is_relative_to(范围):
        raise ValueError("只允许独立用例中的同级目录")
    if any(p.resolve() != p or not p.is_dir() for p in (源, 目标)):
        raise ValueError("不允许路径跳转")
    名 = "越界链接"
    fd = os.open(源, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.symlink(str(目标), 名, dir_fd=fd, target_is_directory=True)
        try:
            初 = os.stat(名, dir_fd=fd, follow_symlinks=False)
            yield 源 / 名
        finally:
            末 = os.stat(名, dir_fd=fd, follow_symlinks=False)
            if ("初" not in locals() or not os.path.samestat(初, 末) or
                not stat.S_ISLNK(末.st_mode) or 末.st_nlink != 1 or
                os.readlink(名, dir_fd=fd) != str(目标)):
                raise RuntimeError("临时链接身份改变，停止清理")
            os.unlink(名, dir_fd=fd)
    finally:
        os.close(fd)
