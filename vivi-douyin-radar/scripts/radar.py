#!/usr/bin/env python3
"""Bounded Douyin collection; stdlib only. Semantic analysis belongs to SKILL.md."""
import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

VERSION = '0.1.2'
HOME = Path.home()/'.local/share/vivi-douyin-radar'
TOOLS = {'detail':'douyin_app_v3_fetch_one_video_by_share_url', 'profile':'douyin_app_v3_handler_user_profile',
 'posts':'douyin_app_v3_fetch_user_post_videos',
 'comments':'douyin_app_v3_fetch_video_comments',
 'replies':'douyin_app_v3_fetch_video_comment_replies'}
class Stop(Exception): pass

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def save(path, value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 tmp=path.with_suffix(path.suffix+'.tmp')
 with open(tmp,'w',encoding='utf-8') as f:
  os.chmod(tmp,0o600);json.dump(value,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)

def adapter():
 for root in [Path.home()/'.agents/skills',Path.home()/'.codex/skills']:
  p=root/'dbs-video-extract/scripts/tikhub_api.py'
  if p.is_file():
   spec=importlib.util.spec_from_file_location('radar_tikhub',p)
   mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
 raise Stop('missing_dependency: dbs-video-extract')

def live_client():
 mod=adapter();key=mod.get_api_key()
 if not key: raise Stop('missing_api_key')
 return lambda kind,params:mod.mcp_tool_call(key,TOOLS[kind],params,20,platform='douyin')

ALLOWED={'www.douyin.com','douyin.com','v.douyin.com','www.iesdouyin.com','iesdouyin.com'}
def safe_url(url):
 p=urllib.parse.urlparse(url)
 if p.scheme!='https' or p.hostname not in ALLOWED or p.username or p.password or p.port not in (None,443):
  raise Stop('only_https_douyin_urls_supported')
 return url
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  safe_url(newurl)
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def creator_id(value):
 if re.fullmatch(r'MS4wLj[A-Za-z0-9_-]{10,}',value):return value
 m=re.search(r'https://[^\s<>\"\']+',value)
 if not m:raise Stop('creator_profile_link_required')
 url=safe_url(m.group().rstrip('，。！？；：、,.!?;:)]}）】》'))
 if urllib.parse.urlparse(url).hostname=='v.douyin.com':
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
   with urllib.request.build_opener(Redirect()).open(req,timeout=20) as r:url=safe_url(r.geturl())
  except Exception:raise Stop('short_link_resolution_failed_use_full_profile_url') from None
 p=urllib.parse.urlparse(url);parts=p.path.strip('/').split('/')
 if 'user' not in parts:raise Stop('creator_profile_required_single_video_use_dbs_video_extract')
 idx=parts.index('user');sec=parts[idx+1] if len(parts)>idx+1 else ''
 if not sec:sec=(urllib.parse.parse_qs(p.query).get('sec_uid') or [''])[0]
 if not re.fullmatch(r'MS4wLj[A-Za-z0-9_-]{10,}',sec):raise Stop('invalid_sec_user_id')
 return sec

def validate(kind,r):
 if not isinstance(r,dict) or r.get('code')!=200 or r.get('error') or r.get('mcp_is_error'):
  code=r.get('status',r.get('code','unknown')) if isinstance(r,dict) else 'unknown'
  raise Stop('api_error_'+(str(code) if isinstance(code,int) else 'unknown'))
 data=r.get('data')
 if not isinstance(data,dict) or data.get('status_code',0) not in (0,None):raise Stop('upstream_error')
 if kind in ('comments','replies') and data.get('status_code')==0 and 'comments' in data and data['comments'] is None and data.get('has_more')==0:
  data=dict(data,comments=[],empty_comments_normalized=True)
 if kind=='detail':
  items=data.get('aweme_details')
  if items is None:
   item=data.get('aweme_detail') or data.get('aweme_info') or data.get('item')
   if isinstance(item,dict):items=[item]
  if isinstance(items,list) and items and all(isinstance(x,dict) and x.get('aweme_id') for x in items):
   return dict(data,aweme_details=items,detail_status='available')
  filters=data.get('filter_list')
  if (items is None or items==[]) and isinstance(filters,list) and filters and all(isinstance(x,dict) and x.get('aweme_id') and 'reason' in x for x in filters):
   return dict(data,aweme_details=[],detail_status='unavailable')
  raise Stop('schema_changed_detail')
 field={'posts':'aweme_list','comments':'comments','replies':'comments','profile':'user'}[kind]
 if kind=='profile':
  if not isinstance(data.get(field),dict):raise Stop('schema_changed_profile')
 else:
  if not isinstance(data.get(field),list):raise Stop('schema_changed_'+field)
  ident='aweme_id' if kind=='posts' else 'cid'
  if any(not isinstance(x,dict) or not x.get(ident) for x in data[field]):raise Stop('schema_changed_id')
 return data

class Run:
 def __init__(self,path,budget,client):
  self.path=Path(path);self.client=client;self.budget=budget
 def __enter__(self):
  self.path.mkdir(parents=True,exist_ok=True)
  self.lock=open(self.path/'.lock','a')
  try:fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:self.lock.close();raise Stop('run_is_busy') from None
  try:
   self.file=self.path/'state.json'
   self.state=read(self.file) if self.file.exists() else {'version':VERSION,'created_at':now(),'budget':self.budget,'requests':{},'mode':'live'}
   save(self.file,self.state);return self
  except Exception:self.__exit__(None,None,None);raise
 def __exit__(self,*args):
  fcntl.flock(self.lock,fcntl.LOCK_UN);self.lock.close()
 def request(self,kind,params):
  digest=hashlib.sha256(json.dumps([kind,params],sort_keys=True).encode()).hexdigest()
  old=self.state['requests'].get(digest)
  if old:
   if old['status']=='success':return read(self.path/'cache'/f'{digest}.json')['data']
   raise Stop('previous_attempt_'+old['status']+'_manual_review_required')
  if any(r['status']!='success' for r in self.state['requests'].values()):raise Stop('run_halted_after_uncertain_or_failed_attempt')
  if len(self.state['requests'])>=self.state['budget']:raise Stop('budget_exhausted')
  entry={'kind':kind,'params':params,'at':now(),'status':'pending'}
  self.state['requests'][digest]=entry;save(self.file,self.state)
  result=None
  try:
   result=self.client(kind,params);data=validate(kind,result)
   # Cache only needed payload and provenance. Never persist headers, params echo or credentials.
   save(self.path/'cache'/f'{digest}.json',{'data':data,'request_id':result.get('request_id'),'source_time':result.get('time_stamp'),'fetched_at':now()})
  except Exception as e:
   # Store structural diagnostics only; never headers, credentials or echoed values.
   diagnostic={'kind':kind,'exception_type':type(e).__name__}
   if isinstance(result,dict):
    diagnostic['code']=result.get('code') if isinstance(result.get('code'),int) else None
    payload=result.get('data')
    if isinstance(payload,dict):
     diagnostic['data_shape']={k:type(v).__name__ for k,v in payload.items() if not any(secret in k.lower() for secret in ('key','token','auth','cookie','secret','header'))}
     diagnostic['status_code']=payload.get('status_code') if isinstance(payload.get('status_code'),int) else None
   diagnostic_path=self.path/'diagnostics'/f'{digest}.json'
   save(diagnostic_path,diagnostic)
   entry['diagnostic_path']=str(diagnostic_path)
   entry['status']='failed' if isinstance(e,Stop) else 'uncertain'
   entry['reason']=str(e) if isinstance(e,Stop) else 'transport_or_local_write_failed'
   save(self.file,self.state);raise Stop(entry['reason']) from None
  entry['status']='success';save(self.file,self.state);return data
 def pages(self,kind,params,field,limit,max_pages):
  cursor=0;seen=set();rows=[];meta={'stop':'page_limit','has_more':None,'pages':0,'available_total':None}
  key='max_cursor' if kind=='posts' else 'cursor';idkey='aweme_id' if kind=='posts' else 'cid'
  for _ in range(max_pages):
   args=dict(params,**{key:cursor,'count':20})
   try:data=self.request(kind,args)
   except Stop as e:meta['stop']=str(e);break
   meta.update(pages=meta['pages']+1,has_more=data.get('has_more'),available_total=data.get('total'))
   before=len(rows)
   for row in data[field]:
    ident=str(row[idkey])
    if ident not in seen:seen.add(ident);rows.append(row)
    if len(rows)>=limit:break
   if len(rows)>=limit:meta['stop']='sample_limit';break
   if not data.get('has_more'):meta['stop']='api_no_more';break
   nxt=data.get(key)
   if len(rows)==before:meta['stop']='no_progress';break
   if nxt is None or nxt==cursor:meta['stop']='cursor_stalled';break
   cursor=nxt
  meta['unique_count']=len(rows)
  return rows,meta

def video(v):
 s=v.get('statistics') or {};a=v.get('author') or {}
 return {'id':str(v['aweme_id']),'url':'https://www.douyin.com/video/'+str(v['aweme_id']),
  'description':v.get('desc',''),'created_at_unix':v.get('create_time'),
  'author':a.get('nickname'),'author_id':a.get('uid'),'pinned':bool(v.get('is_top')),
  'type':v.get('aweme_type'),'likes':s.get('digg_count'),'collects':s.get('collect_count'),
  'comments':s.get('comment_count'),'shares':s.get('share_count'),
  'plays':s.get('play_count') if s.get('play_count',0)>0 else None,
  'duration_ms':(v.get('video') or {}).get('duration'),'transcript_status':'not_collected'}
def comment(c,vid,parent=None,author_id=None):
 uid=str((c.get('user') or {}).get('uid',''))
 return {'id':str(c['cid']),'video_id':str(vid),'parent_id':parent,'text':c.get('text',''),
  'source':'standalone_reply_endpoint' if parent else 'primary_comment_endpoint',
  'likes':c.get('digg_count'),'reply_total':c.get('reply_comment_total'),
  'is_author':uid==str(author_id) if uid and author_id else None,
  'created_at_unix':c.get('create_time')}
def choose(videos,n):
 eligible=[v for v in videos if v['type']==0 and not v['pinned']]
 ranked=sorted(eligible,key=lambda v:((v['likes'] or 0)+(v['collects'] or 0)+(v['shares'] or 0)),reverse=True)
 recent=sorted(eligible,key=lambda v:v['created_at_unix'] or 0,reverse=True)
 chosen=[]
 for v in ranked[:max(1,n-2)]+recent+ranked:
  if v['id'] not in chosen:chosen.append(v['id'])
  if len(chosen)>=n:break
 return chosen

def evidence(run,data):
 data.update(schema_version=1,generated_at=now(),run_created_at=run.state['created_at'],mode=run.state['mode'],
  requests={'attempted':len(run.state['requests']),'successful':sum(x['status']=='success' for x in run.state['requests'].values()),'cap':run.state['budget'],'actual_cost':None},
  limitations=['评论为 API 返回顺序的有界样本，不代表全部用户或随机样本','描述不是逐字稿；未分析实际开头和画面','播放量为零按不可用处理；无完播率、历史粉丝数或成交数据','请求数不是账单；实际费用未核实'])
 save(run.path/'evidence.json',data)
 return {'run':str(run.path),'videos':len(data['videos']),'comments':len(data['comments']),'requests':data['requests'],'coverage':data['coverage']}

def collect(args):
 sec=creator_id(args.creator)
 path=Path(args.run).expanduser() if args.run else HOME/'runs'/ (dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+hashlib.sha256(sec.encode()).hexdigest()[:8])
 with Run(path,args.budget,live_client()) as r:
  contract={'sec_user_id':sec,'videos':args.videos,'comment_videos':args.comment_videos,'comments':args.comments}
  if r.state.get('contract',contract)!=contract:raise Stop('resume_requires_same_collection_parameters')
  r.state['contract']=contract;save(r.file,r.state)
  rows,meta=r.pages('posts',{'sec_user_id':sec,'sort_type':0},'aweme_list',args.videos,3)
  data={'creator_id':sec,'videos':[video(v) for v in rows],'comments':[],'coverage':{'posts':meta},'selection':{}}
  previous=read(r.path/'evidence.json') if (r.path/'evidence.json').exists() else {}
  data['comments']=[c for c in previous.get('comments',[]) if c.get('parent_id')]
  data['coverage'].update({k:v for k,v in previous.get('coverage',{}).items() if k.startswith('reply:')})
  evidence(r,data)
  ids=choose(data['videos'],args.comment_videos)
  data['selection']={'video_ids':ids,'method':'非置顶普通视频，互动绝对量前 N-2 个（至少1）+最新视频补足；偏向高互动，非随机样本'}
  for vid in ids:
   comments,cm=r.pages('comments',{'aweme_id':vid},'comments',args.comments,3)
   author=next(v['author_id'] for v in data['videos'] if v['id']==vid)
   data['comments'].extend(comment(c,vid,author_id=author) for c in comments);data['coverage'][vid]=cm
   evidence(r,data)
  return evidence(r,data)

def replay(args):
 source=Path(args.source).expanduser();raw=read(source/'posts.json');validate('posts',raw)
 with Run(Path(args.run).expanduser(),20,lambda *_:None) as r:
  if (r.path/'evidence.json').exists() or r.state['requests']:raise Stop('replay_requires_empty_run')
  r.state['mode']='offline_replay';save(r.file,r.state)
  vids={str(v['aweme_id']):video(v) for v in raw['data']['aweme_list']}
  data={'creator_id':raw['data'].get('sec_uid'),'videos':list(vids.values()),'comments':[],
   'coverage':{'posts':{'unique_count':len(vids),'has_more':raw['data'].get('has_more'),'source_time':raw.get('time_stamp')}},'selection':{'method':'已有文件回放，原采样方式见来源文件；不是本次实时抓取'},'source_files':[]}
  seen=set()
  files=list(source.glob('selected-comments-*.json'))+list(source.glob('replies-*.json'))
  for f in sorted(files):
   match=re.fullmatch(r'(selected-comments|replies)-(\d+)(?:-(\d+))?\.json',f.name)
   if not match:continue
   kind,vid,parent=match.groups()
   if vid not in vids:raise Stop('comment_video_not_in_posts')
   content=read(f)
   if isinstance(content,dict):validate('replies',content);items=content['data']['comments']
   else:items=content
   for c in items:
    key=(vid,str(c['cid']))
    if key not in seen:data['comments'].append(comment(c,vid,parent,vids[vid]['author_id']));seen.add(key)
   data['source_files'].append({'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
  for vid in vids:
   subset=[c for c in data['comments'] if c['video_id']==vid]
   if subset:data['coverage'][vid]={'primary_unique_count':sum(not c['parent_id'] for c in subset),'reply_unique_count':sum(bool(c['parent_id']) for c in subset),'stop':'source_pagination_not_imported','pages':None,'has_more':None}
  data['source_files'].append({'path':str(source/'posts.json'),'sha256':hashlib.sha256((source/'posts.json').read_bytes()).hexdigest()})
  return evidence(r,data)

def replies(args):
 with Run(Path(args.run).expanduser(),20,live_client()) as r:
  data=read(r.path/'evidence.json')
  if r.state['mode']!='live':raise Stop('offline_run_cannot_make_paid_requests')
  if not any(c['id']==args.comment and c['video_id']==args.video and not c['parent_id'] for c in data['comments']):raise Stop('parent_comment_not_in_sample')
  rows,meta=r.pages('replies',{'item_id':args.video,'comment_id':args.comment},'comments',20,1)
  author=next(v['author_id'] for v in data['videos'] if v['id']==args.video)
  seen={(c['video_id'],c['id']) for c in data['comments']}
  data['comments'].extend(comment(c,args.video,args.comment,author) for c in rows if (args.video,str(c['cid'])) not in seen)
  data['coverage']['reply:'+args.comment]=meta
  return evidence(r,data)

def detail(args):
 if not re.fullmatch(r'\d+',args.video):raise Stop('numeric_video_id_required')
 with Run(Path(args.run).expanduser(),20,live_client()) as r:
  data=r.request('detail',{'share_url':'https://www.douyin.com/video/'+args.video})
  item=next((x for x in data['aweme_details'] if str(x['aweme_id'])==args.video),None)
  filtered=next((x for x in data.get('filter_list',[]) if str(x['aweme_id'])==args.video),None)
  if item is None and filtered is None:raise Stop('detail_video_id_mismatch')
  out={'video_id':args.video,'status':'available' if item else 'unavailable','video':video(item) if item else None,'filter_reason':filtered.get('reason') if filtered else None}
  save(r.path/('detail-'+args.video+'.json'),out)
  return {'video_id':args.video,'status':out['status'],'filter_reason':out['filter_reason'],'output':str(r.path/('detail-'+args.video+'.json'))}

def bounded(low,high):
 def parse(s):
  v=int(s)
  if not low<=v<=high:raise argparse.ArgumentTypeError(f'must be {low}..{high}')
  return v
 return parse

def main():
 os.umask(0o077)
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
 sub.add_parser('doctor',help='Check installed adapter and key presence; no paid requests')
 c=sub.add_parser('collect',help='Fresh bounded creator scan; --run resumes same snapshot')
 c.add_argument('creator');c.add_argument('--run');c.add_argument('--budget',type=bounded(1,20),default=20)
 c.add_argument('--videos',type=bounded(1,50),default=30)
 c.add_argument('--comment-videos',type=bounded(1,5),default=5);c.add_argument('--comments',type=bounded(1,50),default=50)
 q=sub.add_parser('replay',help='Offline import of prior posts/selected-comments/replies files')
 q.add_argument('source');q.add_argument('--run',required=True)
 q=sub.add_parser('replies',help='One page of a sampled comment thread, within original run budget')
 q.add_argument('--run',required=True);q.add_argument('--video',required=True);q.add_argument('--comment',required=True)
 q=sub.add_parser('detail',help='Single video detail; filtered items are unavailable, not schema failures')
 q.add_argument('--run',required=True);q.add_argument('--video',required=True)
 args=p.parse_args()
 try:
  if args.command=='doctor':
   mod=adapter();configured=bool(mod.get_api_key());out={'version':VERSION,'adapter':True,'key_configured':configured,'network_requests':0,'data_home':str(HOME)}
  else:out={'collect':collect,'replay':replay,'replies':replies,'detail':detail}[args.command](args)
  print(json.dumps(out,ensure_ascii=False,indent=2))
 except Stop as e:print(json.dumps({'error':str(e)},ensure_ascii=False));return 2
 except Exception:print(json.dumps({'error':'unexpected_local_or_adapter_error; inspect configuration without displaying credentials'}));return 2
 return 0
if __name__=='__main__':sys.exit(main())
