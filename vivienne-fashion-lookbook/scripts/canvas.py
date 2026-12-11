"""Explicit, account-bound Jimeng operations. Local planning and editing do not call this file."""
import argparse,fcntl,hashlib,json,subprocess,uuid,os
from pathlib import Path
def check(cond,msg):
    if not cond:raise SystemExit(msg)
def load(f):return json.loads(f.read_text())
def store(f,v):
    tmp=f.with_suffix('.part')
    tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2))
    os.replace(tmp,f)
def guard(ledger,requested,limit):
    check(type(requested) is int and requested>=0,'无法核实报价')
    check(type(limit) is int and limit>=0,'未指定本批授权上限')
    total=sum(load(f)['quote'] for f in ledger.glob('*.job'))+requested
    check(total<=limit,f'含已提交和待核任务共 {total}，超过上限 {limit}，未提交')
    return total
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('job',type=Path)
    ap.add_argument('op',choices=['quote','submit','fetch','account'])
    ap.add_argument('keys',nargs='*')
    ap.add_argument('--profile',required=True);ap.add_argument('--account',required=True)
    ap.add_argument('--approved-limit',type=int)
    a=ap.parse_args();d=a.job.resolve();rec=d/'receipts';plan=load(d/'plan.json')
    pid=str(uuid.UUID(plan['project']))
    check(a.profile.strip() and a.account.strip(),'需要明确账号')
    check(a.op=='account' or a.keys,'缺少分镜名')
    check(all(k in plan['shots'] and k in {'A','B','angle',*(f'{i:02}' for i in range(1,17))} for k in a.keys),'未知分镜名')
    if a.op=='submit':check(a.approved_limit is not None and a.approved_limit>0,'未提供正数额度，请使用离线模式')
    def cli(*args,proj=True):
        r=subprocess.run(['dreamina-canvas',*args,*(['--project-id',pid] if proj else []),'--profile',a.profile,'--non-interactive','--format','json'],text=True,capture_output=True)
        j=json.loads(r.stdout or r.stderr)
        check(j.get('ok'),str(j.get('error'))[:420]);return j['data']
    pinned=None
    def identity():
        nonlocal pinned
        info=cli('auth','account',proj=False)
        check(info.get('displayName')==a.account,'当前账号与指定账号不符，停止')
        check(bool(info.get('userId')),'缺少服务端身份标识')
        digest=hashlib.sha256(str(info['userId']).encode()).hexdigest()
        check(pinned is None or digest==pinned,'账号已切换，停止')
        pinned=digest
        return info
    def source(key):
        if key in plan['shots']:
            check((rec/(key+'.ok')).exists(),'先取回并检查 '+key)
            local=d/'assets'/(key+'.png')
            check(local.is_file() and hashlib.sha256(local.read_bytes()).hexdigest()==load(rec/(key+'.ok')),'已验收参考被替换或缺失，停止')
            return load(rec/(key+'.job'))['resource']
        check(key=='product' or key.startswith('style') and key[5:] in plan['shots'],'未知参考')
        path=d/'refs'/(key+'.png');f=rec/(key+'.upload')
        check(hashlib.sha256(path.read_bytes()).hexdigest()==plan['hashes'][key],'输入已变，请新建批次')
        if not f.exists():
            data=cli('resource','upload','--file',str(path),'--name',key)
            store(f,data.get('resourceId') or data['resource']['resourceId'])
        return load(f)
    def getnode(k,shot):
        f=rec/(k+'.node')
        if f.exists():return load(f)
        refs=['res:'+source(key) for key in shot['refs']]
        pro=' '.join('{{'+ref+'}}' for ref in refs)+' '+shot['prompt']
        video=shot['kind']=='video'
        flags=['video','--mode','first_last_frame','--model','seedance_pro_fast','--resolution','1080p','--duration','5'] if video else ['image','--mode','i2i','--model','seedream_5.5','--resolution','2K','--count','1']
        node=cli('node','create',*flags,*sum([['--ref',r] for r in refs],[]),'--ratio',('9:16' if video else shot['ratio']),'--title','Lookbook '+k,'--prompt',pro)['node']['nodeId']
        store(f,node);return node
    def work(k):
        shot=plan['shots'][k];f=rec/(k+'.job');ok=rec/(k+'.ok')
        out=d/'assets'/(k+('.mp4' if shot['kind']=='video' else '.png'))
        if f.exists():
            j=load(f)
            check(j.get('resource'),'有在途或未知回执 '+j['submitId']+'，先核对原任务，不重投')
            if a.op!='fetch': print(k,'已受理，不重投',flush=True);return
            if ok.exists() and out.exists() and load(ok)==hashlib.sha256(out.read_bytes()).hexdigest():print(k,'本地已核');return
            status=cli('operation','wait',j['submitId'],'--timeout','20m','--interval','6s')
            check(status.get('status',status.get('state'))=='succeeded','未核实成功，保留原任务')
            tmp=out.with_name('download-'+out.name)
            cli('resource','download',j['resource'],'--output',str(tmp))
            check(tmp.stat().st_size>0,'空资源')
            os.replace(tmp,out);store(ok,hashlib.sha256(out.read_bytes()).hexdigest());print(k,'已取回',flush=True);return
        check(a.op!='fetch','尚未提交 '+k)
        n=getnode(k,shot);q=cli('node','quote','--node-id',n);cap=q['totalMaxCredits']
        print(k,'报价',cap,flush=True)
        if a.op=='quote':return
        check(len(q.get('items',[]))==1,'意外批量报价')
        total=guard(rec,cap,a.approved_limit)
        check(int(identity()['availableCredits'])>=cap,'余额不足，停止')
        opt=['--credit-token',cli('node','confirm','--node-id',n,'--credit-ceiling',str(cap))['creditConfirmationToken']] if q.get('confirmationRequired') else []
        j=dict(node=n,quote=cap,submitId=str(uuid.uuid5(uuid.NAMESPACE_URL,pid+n)))
        store(f,j)
        res=cli('node','run','--node-id',n,'--submit-id',j['submitId'],*opt)['items'][0]
        j.update(submitId=res['submitId'],resource=res['resources'][0]['resourceId']);store(f,j)
        print(k,'已受理，累计预留',total,flush=True)
    with open(rec/'lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        info=identity();print(a.account,info.get('availableCredits'),flush=True)
        if a.op=='account':return
        bound=rec/'binding.json'
        who=[a.profile,a.account,pinned,hashlib.sha256((d/'plan.json').read_bytes()).hexdigest()]
        if bound.exists():check(load(bound)==who,'账号或计划已变化，禁止复用任务')
        else:store(bound,who)
        proj=rec/'project.json'
        if not proj.exists():
            check(a.op!='fetch','缺少原画布，不新建')
            store(proj,cli('canvas','create','冷白换款 '+plan['sku'][:32],'--project-id',pid,proj=False)['project'])
        print(load(proj)['webUrl'],flush=True)
        for key in a.keys:work(key)
if __name__=='__main__':main()
