from http.server import BaseHTTPRequestHandler,HTTPServer
import uuid
from rag import *
models=['llm',*MODES]
class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,stream=False):
        self.send_response(status)
        self.send_header('Content-Type','text/event-stream' if stream else 'application/json')
        self.end_headers()
        self.wfile.write((data if stream else json.dumps(data,ensure_ascii=False)).encode())
    def do_GET(self):
        if self.path.split('?')[0]!='/v1/models':return self.send({},404)
        self.send(dict(object='list',data=[dict(id=m,object='model',created=1,owned_by='local') for m in models]))
    def do_POST(self):
        if self.path!='/v1/chat/completions':return self.send({},404)
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        mode=body['model']
        messages=[m['content'] for m in body['messages'] if m['role']=='user']
        if not messages or mode not in models:return self.send({},400)
        def as_text(x):
            return x if isinstance(x,str) else ' '.join(t.get('text','') for t in x)
        query=as_text(messages[-1])
        task=query.startswith('### Task')
        if task:
            result='{}'
        else:
            rec=run(query,mode,[as_text(x) for x in messages[:-1]])
            with open('api_log.jsonl','a',encoding='utf8') as f:
                f.write(json.dumps(rec,ensure_ascii=False)+'\n')
            result=rec['display']
        common=dict(id='chatcmpl-'+uuid.uuid4().hex,model=mode,created=int(time.time()))
        msg=dict(role='assistant',content=result)
        if body.get('stream'):
            def chunk(delta,stop):
                obj=dict(**common,object='chat.completion.chunk',choices=[dict(index=0,delta=delta,finish_reason=stop)])
                return 'data: '+json.dumps(obj,ensure_ascii=False)+'\n\n'
            self.send(chunk(msg,None)+chunk({},'stop')+'data: [DONE]\n\n',stream=True)
        else:
            self.send(dict(**common,object='chat.completion',choices=[dict(index=0,message=msg,finish_reason='stop')]))
if __name__=='__main__':
    load()
    HTTPServer((os.getenv('BIND_ADDRESS','127.0.0.1'),8765),Handler).serve_forever()

