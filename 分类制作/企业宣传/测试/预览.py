import sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'制作'))
from 画版 import *
from 声音 import 对齐
d=根/'复核'/('预览'+uuid.uuid4().hex[:8]);d.mkdir()
print(d,flush=True)
包=选择('弧汐光影海报台',None,True)['包']
句=包['分镜']+[片尾(包['品牌'])]
声=对齐({'素材':{'发布':False},'脚本':{'句子':[{'口播':m['文案'],'字幕':m['文案']} for m in 句],'混音':包['混音']}},d,{'用途':私用,'最大帧数':1200})
轴=编排(包,声)
轴['纹理']=制图(包,轴,d/'纹理')
写(d/'时间轴.json',轴)
print(轴["总帧"],flush=True)
执行(['node',程序/'渲染.cjs',d/'时间轴.json',d/'纹理',d,'预览'],超时=220,日志=d/'预览.log')
图=Image.new('RGB',(1440,1215))
for i in range(6):
    with Image.open(d/f'预览{i}.png') as im:图.paste(im.resize((720,405)),(i%2*720,i//2*405))
图.save(d/'总览.jpg',quality=94)
