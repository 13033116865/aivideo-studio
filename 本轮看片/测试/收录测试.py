"""只读回归。负例在内存中替换副本，不改历史清单、回执、原片或当前页。"""
import unittest, json, io
from unittest.mock import patch
from contextlib import redirect_stderr
from 复核 import 复核
import 收录 as gate
import 生成 as build

class 收录测试(unittest.TestCase):
    def setUp(self):
        self.plan=build.片单()
    def test_五片及原件(self):
        r=复核()
        self.assertEqual((r['片数'],r['镜数'],r['图片数'],r['原文预览数']),(5,37,42,9))
    def test_四季单测和其他工作台任务拒收(self):
        for n in ('任务ccf51c252df062feb2e490ec3ef90ee0','任务a1fe8856b113a4dcfcd5648a1ac6410e'):
            with self.subTest(n=n),self.assertRaises(gate.拒收):
                gate.核编号('四季改稿',n)
    def test_四季两阶段证据(self):
        import 四季 as x
        a=gate.读(x.交付目录/'交付.json');t=gate.读(x.交付目录/'时间轴.json')
        logs=[gate.内容(f).decode() for f in x.证据路径]
        self.assertEqual(x.核对工作台(a,t,logs)['复播批次'],'50f410')
        cases=[(0,a['摘要']),(0,'版本 2 修订 9'),(1,'通过 Chrome 真实鼠标事件'),
               (1,'导出稿a02fb794684e44d13612e5f1'),(2,'完整通过 True'),(3,'按新版时码跳播'),
               (3,'回看原片'),(3,'"src":true'),(3,'"shot2":93'),(3,x.任务)]
        for i,s in cases:
            altered=logs.copy()
            self.assertIn(s,logs[i])
            altered[i]=logs[i].replace(s,'异常')
            with self.subTest(字段=s),self.assertRaises(ValueError): x.核对工作台(a,t,altered)
        with self.assertRaises(gate.拒收):x.核对工作台(a|{'草稿':a['草稿']|{'version':3}},t,logs)
    def test_四季原件摘要(self):
        p=self.plan['四季改稿']
        for item in ['关联证据','附档']:
            for key in p[item]:
                with self.subTest(证据=key),self.assertRaises(gate.拒收):
                    gate.核验('四季改稿',p|{item:p[item]|{key:'0'*64}})
    def test_非指定作品拒收(self):
        for name in ('开源解说','数据解析'):
            with self.subTest(name=name),self.assertRaises(gate.拒收):
                gate.核编号(name,'制作2026122701261666e94b9d')
        with self.assertRaises(gate.拒收):
            gate.核编号('数据解析',self.plan['开源解说']['编号'])
    def test_缺片或多片拒收(self):
        for change in ({'数据解析':None},{'四季改稿':{}},{'额外':{}}):
            with self.subTest(change=change),patch.object(build,'读',return_value=self.plan|change),self.assertRaises(gate.拒收):
                build.片单()
    def test_成片或交付摘要变化拒收(self):
        for field in ('成片摘要','交付摘要','分发摘要'):
            with self.subTest(field=field),self.assertRaises(gate.拒收):
                gate.核验('数据解析',self.plan['数据解析']|{field:'0'*64})
    def test_质检字幕及附档摘要变化拒收(self):
        for key,f in [('证据','字幕.srt'),('证据','验收/技术质检.json'),('附档','研读报告.md'),('附档','许可全文.txt')]:
            p=self.plan['数据解析']
            with self.subTest(f=f),self.assertRaises(gate.拒收):
                gate.核验('数据解析',p|{key:p[key]|{f:'0'*64}})
    def test_无效质检拒收(self):
        for ch in ({},{'测试项':False},{'测试项':1}):
            with self.subTest(ch=ch),self.assertRaises(gate.拒收):
                gate.核质检(dict(通过=True,检查=ch))
    def test_分发状态及操作变动拒收(self):
        read=gate.读
        for path,change in [(gate.分发,{'状态':'未通过'}),(gate.分发,{'下游退出码':2}),
           (gate.分发,{'帧数':682}),(gate.分发,{'人工复核':'已评分'}),(gate.分发,{'技术通过项数':17}),
           (gate.根/'开源研读/运行记录/操作20261227013621bc5919f7/状态.json',{'完成':False})]:
            def changed(p):return read(p)|change if path==p else read(p)
            with self.subTest(change=change),patch.object(gate,'读',side_effect=changed),self.assertRaises(gate.拒收):
                gate.核验('数据解析',self.plan['数据解析'])
    def test_字幕与时间轴拒收错位(self):
        t={'总帧':24,'镜头':[{'帧数':24,'首帧':0,'字幕':'一'}]}
        for s in ('1\n00:00:00,000 --> 00:00:01,000\n二','1\n00:00:00,001 --> 00:00:01,000\n一'):
            with self.subTest(s=s),self.assertRaises(gate.拒收):
                gate.核时间轴(t,s)
    def test_越界路径和重复字段(self):
        with self.assertRaises(gate.拒收):gate.正规(gate.本页/'..'/'从这里开始.md')
        with self.assertRaises(gate.拒收):gate.唯一([('a',1),('a',2)])
    def test_中止仅记账不覆盖入口(self):
        before=gate.指纹(build.入口)
        with patch.object(build,'核验',side_effect=gate.拒收('内存负例')),patch.object(build,'落盘') as write,redirect_stderr(io.StringIO()):
            self.assertEqual(build.刷新(),1)
            write.assert_called_once()
            file,data=write.call_args.args
            self.assertEqual(file.parent,gate.本页/'记录')
            self.assertFalse(json.loads(data)['入口更新'])
        self.assertEqual(before,gate.指纹(build.入口))

if __name__=='__main__':unittest.main(verbosity=2)
