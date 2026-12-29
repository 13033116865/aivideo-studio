// 仅读页面的评分维度。所有编号、时码与分值均为本地模拟，禁入真实协议。
const fs=require('node:fs'), assert=require('node:assert/strict'),path=require('node:path');
const page=fs.readFileSync(path.join(__dirname,'../五片人审.html'),'utf8');
const spec=JSON.parse(page.match(/^const data=(.*);$/m)[1]).spec;
assert.deepEqual(spec.map(s=>s.max),[20,20,15,15,10,10,10]);
assert.deepEqual(spec.map(s=>s.name),'叙事与脚本 视觉表现 镜头和剪辑 信息准确性 旁白和音频 字幕和排版 整体节奏'.split(' '));
const r=require('../程序/规则.js')(spec),f={domain:'隔离演练',id:'虚构任务甲',sha:'a'.repeat(64),delivery:'b'.repeat(64),ms:3000,qc:1,shots:[{n:1,start:0,end:1000},{n:2,start:1000,end:3000}]};
const g={verified:true,watched:true,seen:true,heard:true,signed:true,fact:true},d=r.fresh(),tests=[];
function test(name,fn){fn();tests.push(name)}
const ev=(x=d,flags=g)=>r.evaluate(f,x,flags);
test('空表不计总分',()=>assert.equal(ev().总分,null));
d.审片人='虚拟角色';d.核对依据='纯模拟材料';
d.分项.forEach((s,i)=>{s.分数=String(spec[i].max);s.原因='虚构镜头问题'+i});
d.分项[0].分数='5';
test('恰好85且齐备',()=>{assert.equal(ev().总分,85);assert.equal(ev().状态,'草稿达标 · 非正式审核')});
for(const k of Object.keys(g))test('缺少 '+k+' 时阻断',()=>assert.ok(ev(d,{...g,[k]:false}).缺项.length>0));
test('无核对依据',()=>assert.ok(ev({...d,核对依据:' '}).缺项.length));
test('缺署名',()=>assert.ok(ev({...d,审片人:''}).缺项.length));
for(const [k,v] of [['分数',''],['原因','　 '],['原因','待填'],['分数','21'],['分数','3.2'],['分数','-1']]){
 test('不计总分 '+k+'「'+v+'」',()=>{let t=structuredClone(d);t.分项[0][k]=v;assert.equal(ev(t).总分,null)})
}
d.分项[0].分数='0';test('零分有效',()=>assert.equal(ev().总分,80));
d.分项[0].分数='4';
test('84退回并逐镜排查',()=>{const a=ev();assert.equal(a.总分,84);assert.match(a.状态,/退回/);assert.equal(a.返工[0].定位.length,2)});
d.短评.push(r.entry(f,0,1000,'模拟开场问题'));
test('短评在分界归第二镜，按问题出建议',()=>{const a=ev().返工[0];assert.deepEqual(a.定位,[{镜:2,起:1000,止:3000}]);assert.equal(a.责任,'编剧');assert.ok(a.建议.includes('脚本'))});
const raw=r.save(f,d,g);
test('导出重载保留原因和短评',()=>assert.deepEqual(r.restore(f,raw),d));
test('伪改总分和确认无效',()=>{const x=JSON.parse(raw);x.本次评估.总分=99;const a=ev(r.restore(f,JSON.stringify(x)),{});assert.equal(a.总分,84);assert.ok(a.缺项.length)});
for(const k of ['domain','id','sha','delivery'])test('拒绝错配 '+k,()=>assert.throws(()=>r.restore({...f,[k]:'错版'},raw)));
for(const [k,v] of [['毫秒',-1],['毫秒',3001],['镜',1]])test('拦截错误短评 '+k+v,()=>{const x=JSON.parse(raw);x.草稿.短评[0][k]=v;assert.throws(()=>r.restore(f,JSON.stringify(x)))});
test('拒绝坏文件及缺维',()=>{assert.throws(()=>r.restore(f,'{'));const x=JSON.parse(raw);x.草稿.分项.pop();assert.throws(()=>r.restore(f,JSON.stringify(x)))});
test('跳播与静音不计',()=>{assert.equal(r.extend(0,800,1000,200,true),0);assert.equal(r.extend(0,0,1000,100,true),0);assert.equal(r.extend(0,0,100,100,false),0)});
test('正常续播累加',()=>assert.equal(r.extend(200,180,300,121,true),300));
console.log(JSON.stringify({域:'隔离演练',通过:tests.length,测试:tests,写入正式库:false},null,2));
