# 證交所慢速版：每 30 秒一天；被封鎖就停 30 分，連續 3 次封鎖就結束
import sys,os,json,time,datetime,subprocess,glob,csv
ROOT='/home/user/tw-stock-pattern'; sys.path.insert(0,ROOT+'/scripts'); import inst
D=os.path.dirname(os.path.abspath(__file__))+'/inst'
raw={}
def get(url):
    r=subprocess.run(['curl','-s','--compressed','-m','40','-w','\n%{http_code}','-A','Mozilla/5.0',url],capture_output=True).stdout
    b,_,c=r.rpartition(b'\n'); raw['code']=c.decode()
    try: return json.loads(b)
    except Exception: return None
inst.get=get; ds=set()
for p in glob.glob(ROOT+'/data/hist/*.csv'):
    if os.path.basename(p)[:7]>='2025-04': ds|={r['date'] for r in csv.DictReader(open(p))}
todo=[s for s in sorted((x for x in ds if x>='2025-04-20'),reverse=True) if not os.path.exists(f'{ROOT}/data/inst/{s[:4]}/{s[5:7]}{s[8:]}.json')]
time.sleep(1200); blk=0; miss={}
while todo:
    s=todo[0]
    if os.path.exists(f'{D}/{s}.twse'): todo.pop(0); continue
    a=inst.fetch_twse(datetime.date.fromisoformat(s))
    if a: json.dump(a,open(f'{D}/{s}.twse','w')); todo.pop(0); blk=0
    elif raw['code']!='200':
        blk+=1; print(time.strftime('%H:%M'),'封鎖',raw['code'],s,flush=True)
        if blk>=3: break
        time.sleep(1800); continue
    else:
        miss[s]=miss.get(s,0)+1
        if miss[s]>=2: print('缺',s,flush=True); todo.pop(0)
    time.sleep(30)
print('結束，剩',len(todo),flush=True)
