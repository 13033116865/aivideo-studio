const fs=require('node:fs'),path=require('node:path');
const 根=path.resolve(__dirname,'..'), 栈=path.resolve(根,'../../代码库/制作引擎'), 模块=path.join(栈,'node_modules');
const 浏览器=path.join(模块,'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const 核对=p=>{if(!p.startsWith(根+'/')||p!==fs.realpathSync(p))throw Error('越界');return p};
核对(require('node:os').tmpdir());
if (!fs.existsSync(浏览器))throw Error('缺少离线浏览器');
module.exports={根,栈,模块,核对,选项:{browserExecutable:浏览器,onBrowserDownload:()=>{throw Error('禁止下载')},logLevel:'warn'},渲染:require(path.join(模块,'@remotion/renderer'))};
