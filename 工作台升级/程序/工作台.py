"""无通用文件服务。每次启动随机端口、随机会话。预检、状态操作和显式试制使用 POST。"""
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import os, sys, re, json, secrets, threading, subprocess, signal
sys.path.insert(0,str(Path(__file__).resolve().parent))
import 证据 as e
from 草稿 import Store, Conflict, exact
from 出样 import Engine

HOST='127.0.0.1'
STATIC={'/favicon.ico':('图标.svg','image/svg+xml'),'/':('主页.html','text/html; charset=utf-8'),'/ui.css':('样式.css','text/css; charset=utf-8'),
        '/ui.js':('交互.js','text/javascript; charset=utf-8')}
def unique(items):
    e.need(len(items)==len(dict(items)),'重复字段')
    return dict(items)

class Local(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=20
    def verify_request(self,request,addr):
        request.settimeout(12)
        return addr[0]==HOST
    def handle_error(self,request,client_address):pass

class Handler(BaseHTTPRequestHandler):
    server_version='Studio'
    sys_version=''
    def log_message(self,*args):pass
    def reply(self,code,body,mime='application/json; charset=utf-8',extra=None):
        if type(body)!=bytes:body=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','same-origin')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cross-Origin-Opener-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=(), payment=()')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; media-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers()
        self.wfile.write(body)
    def deny(self,code=403,msg='请求不受理'):
        self.reply(code,{'error':msg})
    def send_error(self,code,*args):self.deny(code)
    def guard(self):
        h=self.headers
        if any(len(h.get_all(k,[]))>1 for k in ['Host','Origin','Referer','Sec-Fetch-Site','X-Studio','Content-Length','Content-Type']):return False
        if h.get('Host')!=self.server.addr or 'Transfer-Encoding' in h:return False
        if h.get('Origin',origin)!=origin or h.get('Referer',origin+'/')!=origin+'/':return False
        if not self.requestline.split()[1]==self.path or not re.fullmatch(r'/[a-zA-Z0-9_./-]*',self.path):return False
        if self.path=='/' and self.command=='GET':return h.get('Sec-Fetch-Site','none') in ('none','same-origin')
        if h.get('Sec-Fetch-Site')!='same-origin' or h.get('Referer')!=origin+'/':return False
        if self.command=='POST' and h.get('Origin')!=origin:return False
        if self.path in STATIC or self.path.startswith('/m/'):return self.command=='GET'
        return secrets.compare_digest(h.get('X-Studio','').encode('latin-1'),ticket.encode())
    def media(self):
        seg=self.path.split('/')
        if len(seg)<5 or not secrets.compare_digest(seg[2],ticket):return self.deny()
        kind=seg[3]
        if kind=='sample':
            if len(seg) not in (6,7) or not re.fullmatch('[a-f0-9]{32}',seg[5]):return self.deny(404)
            if len(seg)==7:return self.reply(200,engine.media(seg[4],seg[5],seg[6]),'image/jpeg')
            return self.video(engine.media(seg[4],seg[5]))
        key='/'.join(['p' if kind=='cover' else kind]+seg[4:])
        if kind not in ('v','p','cover') or key not in e.MEDIA:return self.deny(404)
        store.confirm(seg[4])
        name=e.MEDIA[key]
        try:
            b=e.verified(name) if kind=='v' else e.image(name,kind=='cover')
        except Exception:
            e.isolate(seg[4])
            raise e.Blocked()
        e.require(seg[4])
        if kind!='v':return self.reply(200,b,'image/jpeg')
        return self.video(b)
    def video(self,b):
        n=len(b)
        extra={'Accept-Ranges':'bytes'}
        if 'Range' not in self.headers:return self.reply(200,b,'video/mp4',extra)
        m=re.fullmatch(r'bytes=([0-9]{1,10})-([0-9]{0,10})',self.headers['Range'])
        if not m:return self.reply(416,b'',extra={'Content-Range':f'bytes */{n}'})
        start=int(m[1]);end=min(n-1,int(m[2]) if m[2] else n-1)
        if not 0<=start<=end:return self.reply(416,b'',extra={'Content-Range':f'bytes */{n}'})
        extra['Content-Range']=f'bytes {start}-{end}/{n}'
        return self.reply(206,b[start:end+1],'video/mp4',extra)
    def handle_task(self):
        if not self.guard():return self.deny()
        if self.command=='GET':
            if self.path in STATIC:
                name,mime=STATIC[self.path]
                return self.reply(200,e.read_bytes(e.HOME/'界面'/name),mime)
            if self.path.startswith('/m/'):return self.media()
            if self.path in ('/api/state','/api/live'):
                with store.mutex:
                    projects=store.get()
                    allowed={i:f for i,f in films.items() if e.available(f)}
                    state=dict(allowed=list(allowed),blocked=list(e.BLOCKED.values()),ttl=e.remaining(),
                               full=e.FULL,test=test,at=started,active=store.active if store.active in projects else None,
                               revisions={i:p['rev'] for i,p in projects.items() if p['film'] in allowed})
                    if self.path=='/api/state':
                        state.update(films={i:dict(f,available=True) for i,f in allowed.items()},
                                     projects={i:p for i,p in projects.items() if p['film'] in allowed},
                                     learn=e.filtered_learning(allowed))
                    for i in allowed:e.require(i)
                    return self.reply(200,state)
            return self.deny(404)
        if self.path not in ['/api/trial','/api/check','/api/change','/api/stop']:return self.deny(404)
        if self.headers.get('Content-Type')!='application/json':return self.deny(415)
        n=self.headers.get('Content-Length','')
        if not re.fullmatch(r'\d{1,5}',n) or not 2<=int(n)<=48000:return self.deny(413)
        body=json.loads(self.rfile.read(int(n)).decode('utf8'),object_pairs_hook=unique)
        if self.path=='/api/trial':
            if stopping.is_set():return self.deny(409,'工作台正在关闭')
            with busy:
                if stopping.is_set():return self.deny(409,'工作台正在关闭')
                return self.reply(202,engine.submit(body))
        if self.path=='/api/change':
            item=store.apply(body)
            e.require(item['film'])
            return self.reply(200,item)
        if self.path=='/api/check':
            exact(body,'film')
            store.confirm(body['film'])
            if not busy.acquire(False):return self.deny(409,'预检进行中，请稍后重试')
            try:
                result=e.check(films[body['film']])
                store.confirm(body['film'])
                print(e.now(),'只读预检',body['film'],'退出码',result['code'],flush=True)
                return self.reply(200,result)
            finally:busy.release()
        exact(body,'stop')
        if store.active:return self.deny(409,'试制尚未完成，请等本次结束后停止')
        e.need(body['stop'] is True)
        self.reply(200,{'stopped':True})
        stopping.set()
    def do_GET(self):
        try:self.handle_task()
        except e.Blocked:self.deny(403,'该项目已停用，需重新核验')
        except Conflict:self.deny(409,'项目已在另一页面更新。请先复制未保存文字，再刷新读取新版。')
        except (ConnectionError,TimeoutError):pass
        except (ValueError,KeyError,TypeError,RecursionError,OverflowError) as ex:
            self.deny(400,str(ex)[:100] if type(ex)==ValueError else '提交格式错误，未保存')
        except Exception:self.deny(503,'读取或写入失败。请检查原件和草稿目录。')
    do_POST=do_GET

if __name__=='__main__':
    e.need(sys.flags.isolated and sys.dont_write_bytecode and sys.argv[1:] in [[],['隔离验证']])
    test=bool(sys.argv[1:])
    try:
        films=e.load(test)
    except Exception as ex:
        raise SystemExit('启动阻断 · 原件、许可或封存核查未通过。'+str(ex)[:160])
    try:
        store=Store(films,test)
    except BlockingIOError:
        raise SystemExit('本草稿区已有工作台运行。请回到原页面，或先在原终端按 Control+C。')
    except (OSError,ValueError,KeyError,TypeError):
        raise SystemExit('草稿状态异常，未覆盖。请保留原文件，按使用说明恢复。')
    engine=Engine(store)
    busy=threading.Lock()
    stopping=threading.Event()
    started=e.now()
    ticket=secrets.token_urlsafe(32)
    with Local((HOST,0),Handler) as http:
        http.addr=HOST+':'+str(http.server_port)
        origin='http://'+http.addr
        access=origin+'/#'+ticket
        http.timeout=.25
        for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):
            signal.signal(sig,lambda *_:stopping.set())
        print('工作台已就绪',origin,'· 点击页面停止或按 Control+C 退出',flush=True)
        if test:
            # 仅由本地测试父进程通过专用管道接收；不在终端或日志打印会话。
            os.write(3,access.encode()+b'\n');os.close(3)
        else:
            result=subprocess.run(['/usr/bin/open',access],stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if result.returncode:raise SystemExit('无法打开本机浏览器，服务已关闭。')
        while not stopping.is_set():http.handle_request()
        with busy,store.mutex:pass
        engine.wait()
    print(e.now(),'已停止工作台',flush=True)
