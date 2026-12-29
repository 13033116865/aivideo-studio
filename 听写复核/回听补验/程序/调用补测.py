"""沿用前台验证逻辑，仅测试 PyYAML 页。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import 前台补测 as test
test.cases={"调用":test.cases["调用"]}
if __name__=="__main__":test.main()
