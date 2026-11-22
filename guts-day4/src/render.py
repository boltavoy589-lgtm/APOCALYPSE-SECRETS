import sys, subprocess, json, threading, http.server, socketserver, functools, os
from playwright.sync_api import sync_playwright
WEB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'web')
def serve(port):
    h=functools.partial(http.server.SimpleHTTPRequestHandler,directory=WEB)
    class Q(h.func):
        def log_message(self,*a):pass
    hh=functools.partial(Q,directory=WEB)
    socketserver.ThreadingTCPServer.allow_reuse_address=True; s=socketserver.ThreadingTCPServer(('127.0.0.1',port),hh); s.daemon_threads=True
    threading.Thread(target=s.serve_forever,daemon=True).start(); return s
def page(p,port):
    b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files'])
    pg=b.new_page(viewport={'width':1280,'height':720})
    pg.on('console',lambda m:print('JS:',m.text) if m.type=='error' else None)
    pg.goto(f'http://127.0.0.1:{port}/engine.html')
    pg.wait_for_function('window.READY||window.ERR',timeout=60000)
    e=pg.evaluate('window.ERR')
    if e: print(e); sys.exit(1)
    return b,pg
def stills(times,port=8801):
    serve(port)
    with sync_playwright() as p:
        b,pg=page(p,port)
        for t in times:
            pg.evaluate(f'R({t})'); pg.screenshot(path=f'still_{t:06.2f}.png',clip={'x':0,'y':0,'width':1280,'height':720})
        b.close()
def frames(t0,t1,out,port,fps=24):
    serve(port)
    with sync_playwright() as p:
        b,pg=page(p,port)
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        n0,n1=int(round(t0*fps)),int(round(t1*fps))
        for i in range(n0,n1):
            pg.evaluate(f'R({i/fps})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
            if i%48==0: print(i,n1,flush=True)
        ff.stdin.close(); ff.wait(); b.close()
if __name__=='__main__':
    if sys.argv[1]=='still': stills([float(x) for x in sys.argv[2:]])
    else: frames(float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],int(sys.argv[5]))
