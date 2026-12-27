"""Small local-only web interface. Python -m app --backend ollama."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse,json,threading,webbrowser
from assistant import Index,LocalModel,ask,PDF,MODEL,ROOT
def run():
    p=argparse.ArgumentParser();p.add_argument("--backend",choices=["ollama","llamacpp"],default="ollama");p.add_argument("--model",type=Path,default=MODEL);p.add_argument("--port",type=int,default=8765);p.add_argument("--no-browser",action="store_true");a=p.parse_args()
    idx=Index();llm=LocalModel(a.backend,a.model);lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def output(self,data,kind,status=200):
            self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.path=="/":self.output((ROOT/"app.html").read_bytes(),"text/html; charset=utf-8")
            elif self.path=="/curriculum.pdf":self.output(PDF.read_bytes(),"application/pdf")
            elif self.path=="/api/info":self.output(json.dumps({"pages":idx.page_count,"passages":len(idx.passages),"model":llm.model_name,"backend":a.backend}).encode(),"application/json")
            else:self.output(b"Not found","text/plain",404)
        def do_POST(self):
            if self.path!="/api/ask":return self.output(b"Not found","text/plain",404)
            try:
                size=int(self.headers.get("Content-Length",0))
                if not 0<size<10000:raise ValueError("Invalid request")
                d=json.loads(self.rfile.read(size));q=d.get("question","").strip()
                if not 1<=len(q)<=500:raise ValueError("Enter a question of 1-500 characters")
                with lock:result=ask(idx,llm,q,"grounded")
                self.output(json.dumps(result).encode(),"application/json")
            except Exception as e:self.output(json.dumps({"error":str(e)}).encode(),"application/json",400)
    server=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
    url=f"http://127.0.0.1:{a.port}";print(f"CampusDesk running locally: {url}",flush=True)
    if not a.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
if __name__=="__main__":run()
