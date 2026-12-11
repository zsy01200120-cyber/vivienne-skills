#!/usr/bin/env python3
"""Local, template-based macOS Jianying draft builder. Python 3.10+."""
import argparse, copy, hashlib, json, os, platform, shutil, subprocess, sys, time, uuid
from pathlib import Path

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p, obj):
    p=Path(p); tmp=p.with_name(p.name+'.tmp'); tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8'); os.replace(tmp,p)
def uid(): return str(uuid.uuid4()).upper()
def us(s): return round(s*1_000_000)
def need(ok, msg):
    if not ok: raise ValueError(msg)
def path(s): return Path(s).expanduser().resolve()
def media(p):
    import av
    with av.open(str(p)) as c:
        v=next((s for s in c.streams if s.type=='video'),None)
        return {'duration':c.duration/1e6 if c.duration else float(v.duration*v.time_base), 'width':v.width if v else 0,'height':v.height if v else 0}
def track(d,typ): return next(t for t in d['tracks'] if t['type']==typ and t['segments'])
def material(d,seg,category): return next(m for m in d['materials'][category] if m['id']==seg['material_id'])
def config(p):
    c=read(p)
    for k in ('reference','font','draft_root'): c[k]=str(path(c[k]))
    for a in c.get('sounds',{}).values(): a['path']=str(path(a['path']))
    for a in c.get('animations',{}).values(): a['path']=str(path(a['path']))
    return c

def doctor(c):
    errors=[]
    for k in ('reference','font','draft_root'):
        if not Path(c[k]).exists(): errors.append('缺少 '+k+': '+c[k])
    try:
        d=read(c['reference'])
        for t in ('video','text','audio'): track(d,t)
    except Exception as e: errors.append('需要可读JSON参考草稿，含视频、字幕和音效轨：'+str(e))
    try: import av
    except ImportError: errors.append('缺少 av：安装 requirements.txt')
    for name,a in c.get('sounds',{}).items():
        if not Path(a['path']).is_file(): errors.append('缺少音效 '+name)
        if 'audible_onset_s' not in a: errors.append('未校准首响 '+name)
    for name,a in c.get('animations',{}).items():
        if not Path(a['path']).exists(): errors.append('缺少动画 '+name)
    return errors

def build(c, video_path, plan, out, name):
    need(not out.exists(),'输出目录已存在，请用新版本名')
    need(name and name not in ('.','..') and '/' not in name and '\\' not in name,'草稿名无效')
    need(not doctor(c),'环境检查失败：'+str(doctor(c)))
    d=read(c['reference']); original=copy.deepcopy(d); md=media(video_path); fps=30
    clips=plan['clips']; caps=plan['captions']; cues=plan.get('sounds',[])
    need(clips and caps,'选段和字幕不能为空')
    starts={}; cursor=0; end=-1
    for k,a,b,scale in clips:
        need(k not in starts and 0<=a<b<=md['duration']+.001 and a>=end,'选段重复、倒序或超出素材')
        need(1<=scale<=1.12,'倍率超出1～1.12，须先核实构图')
        need(abs((b-a)*fps-round((b-a)*fps))<.001,'每段时长必须对齐30fps输出帧')
        starts[k]=(cursor,a,b);cursor+=b-a;end=b
    def at(t):
        for k,a,b,_ in clips:
            if a-1e-6<=t<=b+1e-6:return starts[k][0]+t-a
        raise ValueError('事件落在被删除区间：'+str(t))
    def tr(a,b):
        x,y=round(at(a)*fps)/fps,round(at(b)*fps)/fps
        need(y>x,'字幕/事件时长为零');return {'start':us(x),'duration':us(y-x)}
    vt=copy.deepcopy(track(d,'video')); vs=vt['segments'][0]; v=copy.deepcopy(material(d,vs,'videos'))
    v.update(id=uid(),path=str(path(video_path)),material_name=Path(video_path).name,duration=us(md['duration']),width=md['width'],height=md['height']);v['material_id']=v['id']
    vt['id']=uid();vt['segments']=[]
    for k,a,b,scale in clips:
        s=copy.deepcopy(vs);s.update(id=uid(),material_id=v['id'],extra_material_refs=[],common_keyframes=[],speed=1.0)
        s['source_timerange']={'start':us(a),'duration':us(b-a)};s['target_timerange']={'start':us(starts[k][0]),'duration':us(b-a)}
        s['clip']['scale']={'x':scale,'y':scale}
        points=plan.get('events',{}).get(k,[])
        need(all(a-1e-6<=t<=b+1e-6 and 1<=z<=1.12 for t,z in points),'关键帧超出片段或倍率范围')
        need(points==sorted(points),'关键帧必须按时间排序')
        if points:
            s['common_keyframes']=[{'id':uid(),'material_id':'','property_type':'KFTypeScaleX','keyframe_list':[{'id':uid(),'time_offset':us(t),'values':[z],'curveType':'Line','left_control':{'x':0,'y':0},'right_control':{'x':0,'y':0},'graphID':'','string_value':''} for t,z in points]}]
        vt['segments'].append(s)
    tt=copy.deepcopy(track(d,'text')); ts=tt['segments'][0]; tm=material(d,ts,'texts');tt['id']=uid();tt['segments']=[]; texts=[];anims=[]
    last=0; yellow=[]
    for cap in caps:
        a,b,txt,hi,anim=cap; r=tr(a,b);need(r['start']>=last,'字幕重叠或倒序');last=r['start']+r['duration']
        need(not hi or hi in txt,'黄字必须是实拍字幕中的连续短语')
        need(not anim or hi==txt,'本版仅独立黄色字幕加动画；混排整句动画需单独确认后实现')
        if hi: yellow.append((r['start'],last,hi))
        m=copy.deepcopy(tm);m['id']=uid(); start=txt.index(hi) if hi else 0; stop=start+len(hi);styles=[]
        for x,y in zip(sorted({0,len(txt),start,stop}),sorted({0,len(txt),start,stop})[1:]):
            color=[1,.9607843,.5372549] if hi and x>=start and y<=stop else [1,1,1]
            styles.append({'range':[x,y],'size':min(11,132/max(1,len(txt))),'font':{'id':'','path':c['font']},'fill':{'content':{'render_type':'solid','solid':{'color':color}}},'shadows':[{'alpha':.9,'angle':-45,'content':{'render_type':'solid','solid':{'color':[0,0,0]}},'diffuse':.025,'distance':5}]})
        m.update(content=json.dumps({'text':txt,'styles':styles},ensure_ascii=False),font_path=c['font'],font_title=Path(c['font']).stem,recognize_text=txt,translate_original_text=txt,words={'start_time':[],'end_time':[],'text':[]},is_rich_text=bool(hi),text_color='#FFFFFF')
        m['base_content']=m['content'];m['fonts']=[];texts.append(m)
        s=copy.deepcopy(ts);s.update(id=uid(),material_id=m['id'],extra_material_refs=[],common_keyframes=[],target_timerange=r)
        s['clip']['transform']['y']=c.get('subtitle_y',-.38);s['clip']['scale']={'x':1,'y':1}
        if anim:
            need(anim in c.get('animations',{}),'未配置动画 '+anim)
            am=next((copy.deepcopy(m) for m in original['materials'].get('material_animations',[]) if any(x.get('name')==anim for x in m.get('animations',[]))),None)
            need(am is not None,'参考草稿缺少动画 '+anim);am['id']=uid()
            am['animations']=[x for x in am['animations'] if x.get('name')==anim]
            for x in am['animations']:x.update(path=c['animations'][anim]['path'],duration=min(300000,r['duration']//2))
            anims.append(am);s['extra_material_refs']=[am['id']]
        tt['segments'].append(s)
    atc=copy.deepcopy(track(d,'audio')); ats=atc['segments'][0];atm=material(d,ats,'audios');atc['id']=uid();atc['segments']=[];audios=[]; last_end=-1
    for cue in cues:
        t=us(round(at(cue['source'])*fps)/fps);snd=cue['sound'];need(snd in c['sounds'],'未配置音效 '+snd)
        need(any(a<=t<b and h==cue['highlight'] for a,b,h in yellow),'音效未对齐对应黄字区间')
        need(t>=last_end,'音效重叠');asset=c['sounds'][snd]; on=asset['audible_onset_s'];dur=cue['duration'];volume=cue['volume']
        need(on>=0 and dur>0 and on+dur<=media(asset['path'])['duration']+.001,'音效范围超出文件')
        need(0<volume<=2,'音量需在0～2之间，交付前实音试听')
        m=copy.deepcopy(atm);m.update(id=uid(),path=asset['path'],name=snd,duration=us(media(asset['path'])['duration']));audios.append(m)
        s=copy.deepcopy(ats);s.update(id=uid(),material_id=m['id'],extra_material_refs=[],common_keyframes=[],source_timerange={'start':us(on),'duration':us(dur)},target_timerange={'start':t,'duration':us(dur)},volume=volume,speed=1.0)
        need(t+us(dur)<=us(cursor),'音效尾音超出成片');last_end=t+us(dur);atc['segments'].append(s)
    need(any(a<3000000 for a,b,h in yellow) and any(s['target_timerange']['start']<3000000 for s in atc['segments']),'开头3秒必须有黄字和音效')
    d.update(id=uid(),name=name,fps=fps,duration=us(cursor),tracks=[vt,tt,atc],relationships=[],path='',static_cover_image_path='',canvas_config={'width':md['width'],'height':md['height'],'ratio':'original'})
    d['materials']={k:[] for k in d['materials']};d['materials'].update(videos=[v],texts=texts,material_animations=anims,audios=audios)
    # Remove copied machine identity; recipient's local platform is attached on installation.
    d['platform']={'os':'mac'};d['last_modified_platform']={'os':'mac'}
    out.mkdir(parents=True)
    write(out/'draft_content.json',d);write(out/'plan.json',plan)
    write(out/'qc.json',{'structure':'passed','native_preview':'pending','listening':'pending','speech_completeness':'agent_review_required','duration':cursor,'note':'结构通过不等于实拍台词、2～3帧气口、音效听感已验证'})
    return {'draft':str(out),'duration':cursor,'captions':len(texts),'sounds':len(audios)}

def editor_closed():
    need(platform.system()=='Darwin','安装仅支持macOS')
    p=subprocess.run(['ps','-axo','comm='],capture_output=True,text=True)
    need(p.returncode==0,'无法检测剪映进程，停止安装')
    need(not any(Path(x.strip()).name in ('JianyingPro','VideoFusion-macOS') for x in p.stdout.splitlines()),'剪映仍在运行；请自行Cmd+Q退出后重试，不会替你关闭应用')

def install(c,src):
    editor_closed();root=path(c['draft_root']);reg=root/'root_meta_info.json';raw=reg.read_bytes();r=json.loads(raw);d=read(src/'draft_content.json');name=d['name']
    need(name and name not in ('.','..') and '/' not in name and '\\' not in name,'无效草稿名')
    dest=root/name;need(not dest.exists() and not any(e.get('draft_name')==name for e in r.get('all_draft_store',[])),'同名草稿已存在，使用新版本名')
    local=read(c['reference']).get('platform',{});need(local.get('os')=='mac' and local.get('device_id'),'参考草稿缺少本机平台信息，请用本机剪映创建参考草稿')
    stage=root/('.vivienne-'+uuid.uuid4().hex);stage.mkdir();(stage/'Resources').mkdir()
    try:
        # Copy all path fields, including fonts/animation folders, so draft does not depend on source locations.
        copied={}
        def rebase(obj):
            if isinstance(obj,list):
                for x in obj:rebase(x)
            elif isinstance(obj,dict):
                for k,val in list(obj.items()):
                    if k in ('path','font_path') and isinstance(val,str) and val:
                        p=path(val);need(p.exists(),'资源缺失：'+val)
                        if str(p) not in copied:
                            rel='Resources/'+hashlib.sha256(str(p).encode()).hexdigest()[:16]+'-'+p.name
                            if p.is_dir():shutil.copytree(p,stage/rel)
                            else:shutil.copy2(p,stage/rel)
                            copied[str(p)]=str(dest/rel)
                        obj[k]=copied[str(p)]
                    elif k in ('content','base_content') and isinstance(val,str):
                        try: inner=json.loads(val)
                        except (ValueError,TypeError): continue
                        rebase(inner);obj[k]=json.dumps(inner,ensure_ascii=False)
                    else:rebase(val)
        rebase(d['materials']);d['platform']=local;d['last_modified_platform']=local
        now=us(time.time());meta={'draft_id':d['id'],'draft_name':name,'draft_fold_path':str(dest),'draft_root_path':str(root),'tm_draft_create':now,'tm_draft_modified':now,'tm_duration':d['duration']}
        write(stage/'draft_content.json',d);write(stage/'draft_info.json',d);write(stage/'draft_meta_info.json',meta)
        entry=dict(meta,draft_json_file=str(dest/'draft_info.json'),draft_cover='',draft_is_invisible=False,draft_is_cloud_temp_draft=False,draft_type='',cloud_draft_sync=False,streaming_edit_draft_ready=True,tm_draft_removed=0,draft_timeline_materials_size=sum(p.stat().st_size for p in (stage/'Resources').rglob('*') if p.is_file()))
        editor_closed();need(reg.read_bytes()==raw,'草稿索引发生变化，请重试')
        backup=reg.with_name(reg.name+'.'+uuid.uuid4().hex+'.bak');shutil.copy2(reg,backup)
        stage.rename(dest)
        try:
            r.setdefault('all_draft_store',[]).insert(0,entry);write(reg,r)
        except BaseException:
            dest.rename(stage);shutil.copy2(backup,reg);raise
        return {'installed':str(dest),'registry_backup':str(backup),'native_preview':'pending'}
    finally:
        if stage.exists():shutil.rmtree(stage)

def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='cmd',required=True)
    for cmd in ('doctor','build','install'):
        p=sp.add_parser(cmd);p.add_argument('--config',required=True)
        if cmd=='build':
            for key in ('video','plan','out','name'):p.add_argument('--'+key,required=True)
        if cmd=='install':p.add_argument('--draft',required=True)
    p=sp.add_parser('transcribe');p.add_argument('--video',required=True);p.add_argument('--model',required=True,help='已下载faster-whisper模型的本地路径');p.add_argument('--out',required=True)
    a=ap.parse_args()
    if a.cmd=='transcribe':
        from faster_whisper import WhisperModel
        need(path(a.model).is_dir(),'请先自行下载模型到本地目录');need(not path(a.out).exists(),'转写输出已存在')
        m=WhisperModel(str(path(a.model)),device='cpu',compute_type='int8');segments,info=m.transcribe(a.video,language='zh',word_timestamps=True,vad_filter=True)
        result={'segments':[{'start':s.start,'end':s.end,'text':s.text,'words':[{'start':w.start,'end':w.end,'word':w.word} for w in s.words or []]} for s in segments]};write(a.out,result);print(a.out);return
    c=config(a.config)
    if a.cmd=='doctor':
        e=doctor(c);print(json.dumps({'errors':e,'ready':not e},ensure_ascii=False,indent=2));sys.exit(bool(e))
    if a.cmd=='build':result=build(c,path(a.video),read(a.plan),path(a.out),a.name)
    else:result=install(c,path(a.draft))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':
    try:main()
    except Exception as e:print('ERROR: '+str(e),file=sys.stderr);sys.exit(1)
