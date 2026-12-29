"""本机单进程顺序转写，字幕内容不传给推理进程。"""
import json
import os
import signal
import struct
import subprocess
import sys
import time
from 证据 import 程序, 限制, 需, 摘要, 解析, 时间, 写


class 单路:
    def __init__(self, d):
        self.d=d
        self.进程=None
        self.次数=0

    def __enter__(self):
        self.err=(self.d/"引擎日志.txt").open("xb")
        self.进程=subprocess.Popen([sys.executable,"-I","-B",str(程序/"盲听.py")],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.err)
        try:
            self.配置=self.接收()
            写(self.d/"引擎.json",self.配置)
            return self
        except BaseException:
            self.__exit__(True,None,None)
            raise

    def 接收(self):
        b=self.进程.stdout.readline(2**20)
        需(b.endswith(b"\n"),"引擎未完整返回，请看引擎日志")
        return 解析(b)

    def 识别(self,raw):
        self.次数+=1
        需(self.次数<=30 and len(raw)<=限制["媒体秒"]*64000,"超出单批限制")
        time.sleep(.3)
        self.进程.stdin.write(struct.pack(">I",len(raw))+raw)
        self.进程.stdin.flush()
        r=self.接收()
        需(r["音频摘要"]==摘要(raw) and r["样本数"]==len(raw)//4 and r["原转写"]["language"]=="zh","音轨摘要或语言不符")
        r.update(序号=self.次数,接收时间=时间())
        return r

    def __exit__(self,typ,exc,tb):
        p=self.进程
        try:
            if typ:
                p.kill()
            p.stdin.close()
            p.wait(timeout=6)
            if typ is None:
                需(p.returncode==0,"引擎退出异常")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            self.err.close()
