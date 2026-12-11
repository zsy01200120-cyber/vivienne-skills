#!/usr/bin/env python3
"""Local plaintext-draft registrar. Standard library only; no MCP/network/account access."""
import argparse, csv, hashlib, io, json, os, pathlib, platform, shutil, subprocess, tempfile, time, uuid
P=pathlib.Path

def read(p):
    try:
        d=json.loads(p.read_text(encoding='utf-8-sig'))
        if not isinstance(d,dict):raise ValueError('JSON object required')
        return d
    except (ValueError,UnicodeError) as e:raise RuntimeError(f'不是可读明文草稿或登记文件：{p}') from e

def write(p,d):
    q=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    q.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8');os.replace(q,p)

def default_root():
    if platform.system()=='Darwin':return P.home()/'Movies/JianyingPro/User Data/Projects/com.lveditor.draft'
    if platform.system()=='Windows':return P(os.environ.get('LOCALAPPDATA',str(P.home()/'AppData/Local')))/'JianyingPro/User Data/Projects/com.lveditor.draft'
    raise RuntimeError('仅支持macOS和Windows；不会猜测其他系统目录')

def running():
    if platform.system()=='Darwin':
        for name in ['VideoFusion-macOS','JianyingPro']:
            r=subprocess.run(['pgrep','-x',name],capture_output=True)
            if r.returncode==0:return True
            if r.returncode!=1:raise RuntimeError('进程检查失败，停止写入')
        return False
    if platform.system()=='Windows':
        r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,check=True)
        return any(row and row[0].lower() in ['jianyingpro.exe','videofusion.exe','videofusion-macos.exe'] for row in csv.reader(io.StringIO(r.stdout)))
    raise RuntimeError('无法检查当前系统的剪映进程')

def registry(root):
    r=read(root/'root_meta_info.json')
    if not isinstance(r.get('all_draft_store'),list):raise RuntimeError('登记格式不支持，保留原文件，请提供当前版本适配器')
    return r

def prepare(source,root,name,work):
    if not name or name in ['.','..'] or any(x in name for x in '/\\<>:"|?*') or name.endswith(('.', ' ')):raise RuntimeError('草稿名称非法')
    target=root/name
    if target.exists():raise RuntimeError('同名草稿已存在，请换独立版本名；禁止覆盖')
    d=read(source/'draft_content.json')
    if not isinstance(d.get('tracks'),list) or not isinstance(d.get('materials'),dict):raise RuntimeError('缺少时间线或素材结构')
    if (source/'Timelines').exists():raise RuntimeError('输入含原生多时间线，请先生成独立明文导出，不直接改已有工程')
    work.mkdir();resources=work/'Resources';resources.mkdir();copied={}
    def resource(raw):
        q=P(raw).expanduser();q=q if q.is_absolute() else source/q
        if not q.exists():raise RuntimeError(f'资源缺失：{q}')
        q=q.resolve()
        if q not in copied:
            name=hashlib.sha256(str(q).encode()).hexdigest()[:12]+'-'+q.name
            dest=resources/name
            if q.is_dir():shutil.copytree(q,dest)
            else:shutil.copy2(q,dest)
            copied[q]=str(target/'Resources'/name)
        return copied[q]
    def walk(x):
        if isinstance(x,list):return [walk(v) for v in x]
        if isinstance(x,dict):
            return {k:resource(v) if k in ['path','font_path','media_path'] and isinstance(v,str) and v else walk(v) for k,v in x.items()}
        if isinstance(x,str) and x.startswith('{'):
            try:v=json.loads(x)
            except ValueError:return x
            return json.dumps(walk(v),ensure_ascii=False)
        return x
    d['materials']=walk(d['materials'])
    # Keep source schema/platform produced for this computer; do not invent version or fingerprint.
    d.update(id=str(uuid.uuid4()).upper(),name=name,path='',static_cover_image_path='')
    now=time.time_ns()//1000
    for filename in ['draft_content.json','draft_info.json']:write(work/filename,d)
    meta={'draft_id':d['id'],'draft_name':name,'draft_fold_path':str(target),'draft_root_path':str(root),'tm_draft_create':now,'tm_draft_modified':now,'tm_duration':d.get('duration',0),'draft_materials':[]}
    write(work/'draft_meta_info.json',meta)
    for f in ['draft_cover.jpg','封面.png']:
        if (source/f).is_file():shutil.copy2(source/f,work/f)
    size=sum(f.stat().st_size for f in resources.rglob('*') if f.is_file())
    entry={'draft_id':d['id'],'draft_name':name,'draft_fold_path':str(target),'draft_root_path':str(root),'draft_json_file':str(target/'draft_info.json'),'draft_cover':str(target/'draft_cover.jpg'),'tm_draft_create':now,'tm_draft_modified':now,'tm_draft_removed':0,'tm_duration':d.get('duration',0),'draft_timeline_materials_size':size,'draft_type':'','draft_is_invisible':False,'draft_is_cloud_temp_draft':False,'draft_is_ai_shorts':False,'draft_is_web_article_video':False,'cloud_draft_cover':False,'cloud_draft_sync':False,'streaming_edit_draft_ready':True,'draft_new_version':''}
    return entry

def install(source,root,name):
    if running():raise RuntimeError('剪映仍运行，请保存并完全退出；连接器不会强制退出')
    root=root.resolve();r=registry(root)
    if any(x.get('draft_name')==name for x in r['all_draft_store']):raise RuntimeError('登记列表已有同名草稿，请换名')
    lock=root/'.vivienne-connector.lock'
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise RuntimeError('存在连接器写入锁，请确认没有其他写入任务后再处理')
    os.close(fd);temp=P(tempfile.mkdtemp(prefix='.vivienne-stage-',dir=root));stage=temp/'draft';target=root/name;committed=False
    try:
        entry=prepare(source,root,name,stage)
        if running():raise RuntimeError('剪映已重新启动，取消登记')
        # Reload after resource copying to preserve concurrent external changes.
        r=registry(root)
        if target.exists() or any(x.get('draft_name')==name for x in r['all_draft_store']):raise RuntimeError('同名草稿已出现，取消登记')
        backup=root/('root_meta_info.'+str(time.time_ns())+'.bak');shutil.copy2(root/'root_meta_info.json',backup)
        os.replace(stage,target)
        try:
            r['all_draft_store'].insert(0,entry);write(root/'root_meta_info.json',r)
        except BaseException:
            os.replace(target,stage);raise
        committed=True
        assert any(x.get('draft_id')==entry['draft_id'] for x in registry(root)['all_draft_store'])
        return {'status':'已登记 待原生打开与听审','draft':str(target),'registry_backup':str(backup),'native_open_verified':False}
    finally:
        shutil.rmtree(temp);lock.unlink(missing_ok=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('command',choices=['doctor','check','install']);ap.add_argument('--root');ap.add_argument('--source');ap.add_argument('--name');a=ap.parse_args();root=P(a.root).expanduser() if a.root else default_root()
    if a.command=='doctor':print(json.dumps({'os':platform.system(),'root':str(root),'registry_readable':bool(registry(root)),'editor_running':running(),'windows_native_verified':False},ensure_ascii=False));return
    if not a.source or not a.name:ap.error('check/install需要--source和--name')
    source=P(a.source).expanduser().resolve()
    if a.command=='install':result=install(source,root,a.name)
    else:
        registry(root)
        with tempfile.TemporaryDirectory() as tmp:entry=prepare(source,root,a.name,P(tmp)/'draft')
        result={'status':'资源与结构检查通过 未写入剪映 未验证原生加载','name':entry['draft_name']}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':
    try:main()
    except Exception as e:raise SystemExit('连接器停止：'+str(e))
