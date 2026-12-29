"""识别 GitHub 在仓库根展示的折叠目录。只使用树实际声明的路径，绝不合成父层请求。"""
from 公共 import 路径, 需
import keyword
import re

跳过 = frozenset('test tests docs tools examples scripts benchmarks build dist ci checks demo packaging vendor wheels'.split())


def 条目(父, 项):
    需(父 == '' or 路径(父), '父目录非法')
    表 = {}
    for v in 项:
        p, t = v['path'], v['contentType']
        # 普通的隐藏文件及其他层级保持上游过滤。折叠只在根层 src、lib 下开放。
        if not 父 and isinstance(p, str) and p.startswith(('src/', 'lib/')):
            需(路径(p) and re.fullmatch(r'(?:src|lib)/[a-zA-Z][a-zA-Z0-9_]*', p)
              and t == 'directory', '非法折叠目录或非目录')
            名 = p.partition('/')[2]
            需(名.lower() not in 跳过 and not keyword.iskeyword(名), '排除目录或无效包名')
        elif not 路径(p) or p.rpartition('/')[0] != 父:
            continue
        需(p not in 表, '目录项重复')
        表[p] = t
    if not 父:
        折叠 = [p for p in 表 if '/' in p]
        需(not 折叠 or (len(折叠) == 1 and not {'src','lib'}.intersection(表)), '目录有歧义')
    return 表


def 包根(top):
    折叠 = [p for p in top if '/' in p]
    if 折叠:
        return 折叠[0], True
    return next((s for s in ('src','lib') if top.get(s) == 'directory'), ''), False


def 核包(base, items):
    需(items.get(base + '/__init__.py') == 'file', '折叠目录缺少直属 __init__.py')
