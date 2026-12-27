from corpus import *
from dotenv import load_dotenv
import os,time
from llama_cpp import Llama,LlamaGrammar
load_dotenv()
MODEL=None
def load():
    global MODEL
    if MODEL is None:
        path=os.environ.get('METAQA_GGUF')
        if not path:
            from huggingface_hub import hf_hub_download
            path=hf_hub_download('Qwen/Qwen2.5-1.5B-Instruct-GGUF','qwen2.5-1.5b-instruct-q5_k_m.gguf',revision='91cad51170dc346986eccefdc2dd33a9da36ead9')
        MODEL=Llama(model_path=path,n_ctx=4096,n_threads=5,n_gpu_layers=0,seed=42,verbose=False)
    return MODEL
REFUSE='Недостаточно данных.'
def call(system,user,limit=60,grammar=None):
    resp=load().create_chat_completion(messages=[dict(role='system',content=system),dict(role='user',content=user)],temperature=0,max_tokens=limit,grammar=grammar)
    return resp['choices'][0]['message']['content'].strip(),resp['usage']
def baseline(q):
    text,usage=call('Кратко ответь на вопрос о кино по памяти. Названия и имена пиши в оригинале. Если не знаешь, ответь «Недостаточно данных.».',q)
    return dict(question=q,mode='llm',answer=text,display=text,context=[],found=[],trace=[],tools=0,llm=1,error=None,input_tokens=usage['prompt_tokens'],output_tokens=usage['completion_tokens'])
if __name__=='__main__':
    with open('baseline.jsonl','w',encoding='utf8') as f:
        for x in read('golden_set.jsonl'):
            if x['split']!='test':continue
            r=baseline(x['question'])
            print(x['id'],r['answer'],flush=True)
            f.write(json.dumps(dict(id=x['id'],**r),ensure_ascii=False)+'\n')
            f.flush()
