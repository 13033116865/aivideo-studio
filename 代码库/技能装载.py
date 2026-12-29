from pathlib import Path
import re
根=Path(__file__).resolve().parent
角色顺序="总导演 研究员 编剧 分镜导演 视觉设计师 素材管理 动画设计师 音频导演 视频剪辑师 质量评估师".split()

def 加载(目录=根/"技能库"):
    表={}
    for f in sorted(目录.glob("*/SKILL.md")):
        if f.is_symlink() or f.parent.is_symlink() or f.resolve().parent.parent!=目录:
            raise ValueError("拒绝技能路径重定向")
        开头,头,正文=f.read_text().split("---",2)
        参数=dict(行.split(": ",1) for 行 in 头.strip().splitlines())
        if 开头 or not re.fullmatch("[a-z]+(-[a-z]+)+",参数["name"]) or 参数["version"]!="1.0.0":
            raise ValueError("技能版本或标识错误")
        for 节 in "使用条件 执行流程 工具说明 输入输出格式 质量标准 失败处理 测试用例 实际案例".split():
            if "## "+节+"\n" not in 正文:raise ValueError(f"技能缺少{节}")
        if 参数["role"] in 表 or not all(参数.get(k) for k in ["description","inputs","output","tools"]):
            raise ValueError("技能冲突或空协议")
        表[参数["role"]]=参数
    if len({p["name"] for p in 表.values()})!=9 or set(表)!=(set(角色顺序)-{"总导演","素材管理"})|{"复盘"}:
        raise ValueError("技能清单与调度协议不符")
    return 表
