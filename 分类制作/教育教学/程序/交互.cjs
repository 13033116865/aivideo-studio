// 只操作子进程的新空白页。复用已有 Remotion 浏览器，未连接用户浏览器。
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'), [dest,raw]=process.argv.slice(2);
const spec=JSON.parse(raw), vals=spec.数据.map(String), formula='=AVERAGE(B2:B5)';
assert.equal(process.env['教学隔离'],'启用');
assert.equal(fs.realpathSync(dest),dest);
assert([root+'/生产任务/',root+'/验证记录/'].some(d=>dest.startsWith(d)));
assert(os.tmpdir().startsWith(root+'/隔离缓存/'));
const browser=path.resolve(root,'../../代码库/制作引擎/node_modules/.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const {openBrowser}=require(path.resolve(root,'../../代码库/制作引擎/node_modules/@remotion/renderer'));
let page,chrome;
async function send(method,params={}){
 const r=await page._client().send(method,params);
 if(r.type==='error')throw Error(method+' '+r.error);
 return r.value;
}
const read=async expression=>{
 const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
 if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));
 return r.result.value;
};
const click=async key=>{
 const point=await read("(()=>{const e=document.getElementById('"+key+"').getBoundingClientRect();return {x:e.left+e.width/2,y:e.top+e.height/2}})()");
 for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{...point,button:'left',clickCount:1,type});
 assert.equal(await read('document.activeElement.id'),key);
};
const type=text=>send('Input.insertText',{text});
const enter=async()=>{for(const type of ['rawKeyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:'Enter',code:'Enter',windowsVirtualKeyCode:13})};
const selectAll=()=>send('Input.dispatchKeyEvent',{type:'rawKeyDown',key:'a',code:'KeyA',commands:['selectAll']});
const shots=[],dir=path.join(dest,'纹理');fs.mkdirSync(dir);
async function snap(name){
 await read('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))');
 const state=await read('window.readSheet()');
 const {data}=await send('Page.captureScreenshot',{format:'png',fromSurface:true});
 fs.writeFileSync(path.join(dir,name+'.png'),Buffer.from(data,'base64'),{flag:'wx'});
 shots.push({截图:name,...state,diary:state.diary.length});
 console.log(name,state.active,state.data,state.display);
 return state;
}
async function run(){
 chrome=await openBrowser('chrome',{browserExecutable:browser,onBrowserDownload:()=>{throw Error('离线禁止下载')},logLevel:'warn'});
 page=await chrome.newPage({context:()=>null,logLevel:'warn',indent:false,pageIndex:0,onBrowserLog:null,onLog:()=>{}});
 await page.setViewport({width:1024,height:656,deviceScaleFactor:1});
 const frameId=(await send('Page.getFrameTree')).frameTree.frame.id;
 const html=fs.readFileSync(path.join(root,'练习资料/阅读练习.html'),'utf8');
 await send('Page.setDocumentContent',{frameId,html});
 assert.equal(await read('location.href'),'about:blank');
 assert(await read('document.fonts.ready.then(()=>document.body.scrollWidth<=1024&&document.body.scrollHeight<=656)'));
 await click('B2'); await snap('定位');
 for(let i=0;i<4;i++){
  assert.equal(await read('document.activeElement.id'),'B'+(i+2));
  await type(vals[i]);await snap('数据'+(i+1));if(i!==3)await enter();
 }
 await click('B6');await snap('选中');
 await type('=AVERAGE(');await snap('函数');
 await type('B2:B5');await snap('范围');await type(')');await snap('公式');
 await enter();const first=await snap('初算');assert.equal(first.formula,formula);
 await click('B5');await selectAll();await type(String(spec.新值));await enter();
 const second=await snap('重算');assert.equal(second.formula,formula);
 assert.deepEqual(second.data,[...vals.slice(0,3),String(spec.新值)]);
 // 追加负例，不把错误画面混入成片。
 await click('B6');await selectAll();await type('=AVERAGE(B2:B6)');await enter();
 const bad=await read('readSheet()');assert(!bad.formula&&bad.msg.includes('检查公式'));
 assert(bad.diary.length>0&&bad.diary.every(e=>e.trusted));
 fs.writeFileSync(path.join(dest,'浏览器实测.json'),JSON.stringify({页面:'自制本地阅读练习页',范围:'CDP 实际键鼠与输入事件的状态截图，无连续录屏',shots,events:bad.diary,拒绝自引用:bad.msg},null,2),{flag:'wx'});
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(chrome)await chrome.close({silent:true})});
