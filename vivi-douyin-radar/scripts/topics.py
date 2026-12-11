#!/usr/bin/env python3
"""Persist evidence-backed proposals and explicit user feedback outside the knowledge vault."""
import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import sys
from radar import HOME, Stop, now, read, save

@contextlib.contextmanager
def ledger(home):
 home=Path(home);home.mkdir(parents=True,exist_ok=True)
 with open(home/'.topics.lock','a') as f:
  fcntl.flock(f,fcntl.LOCK_EX)
  path=home/'topics.json'
  data=read(path) if path.exists() else {'schema_version':1,'topics':[],'feedback':[]}
  yield data
  save(path,data)

def add(home,items):
 if not isinstance(items,list) or not items:raise Stop('nonempty_topic_array_required')
 with ledger(home) as data:
  ids={x['id'] for x in data['topics']}
  keys={(x['audience_problem'].strip(),x['deliverable'].strip()) for x in data['topics']}
  for item in items:
   for field in ['id','title','audience_problem','deliverable','fit','validation','novelty']:
    if not isinstance(item.get(field),str) or not item[field].strip():raise Stop('missing_'+field)
   if not isinstance(item.get('outline'),list) or len(item['outline'])<3:raise Stop('outline_requires_three_steps')
   refs=item.get('evidence')
   if not isinstance(refs,list) or not refs:raise Stop('evidence_required')
   for ref in refs:
    if not isinstance(ref,dict):raise Stop('invalid_evidence_reference')
    path=Path(ref.get('run',''))
    if not path.is_absolute() or not path.is_file() or path.name!='evidence.json':raise Stop('absolute_evidence_file_required')
    ev=read(path);vid=ref.get('video_id');cid=ref.get('cid')
    if not any(v['id']==vid for v in ev['videos']):raise Stop('unknown_video_evidence')
    if cid and not any(c['id']==cid and c['video_id']==vid for c in ev['comments']):raise Stop('unknown_comment_evidence')
   key=(item['audience_problem'].strip(),item['deliverable'].strip())
   if item['id'] in ids or key in keys:raise Stop('duplicate_topic')
   ids.add(item['id']);keys.add(key)
   data['topics'].append(dict(item,status='proposed',proposed_at=now()))
 return {'added':len(items)}

def feedback(home,ident,status,note):
 if status not in ('adopted','rejected','published'):raise Stop('invalid_status')
 if not note.strip():raise Stop('user_feedback_source_required')
 with ledger(home) as data:
  item=next((x for x in data['topics'] if x['id']==ident),None)
  if item is None:raise Stop('unknown_topic')
  data['feedback'].append({'id':ident,'status':status,'note':note,'source':'user_report_unverified','at':now()})
  item['status']=status
 return {'id':ident,'status':status}

def main():
 os.umask(0o077)
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',default=str(HOME))
 sub=p.add_subparsers(dest='command',required=True)
 q=sub.add_parser('add');q.add_argument('json_file')
 q=sub.add_parser('feedback');q.add_argument('id');q.add_argument('status',choices=['adopted','rejected','published']);q.add_argument('--note',required=True)
 sub.add_parser('list')
 args=p.parse_args()
 try:
  if args.command=='add':out=add(Path(args.home),read(args.json_file))
  elif args.command=='feedback':out=feedback(Path(args.home),args.id,args.status,args.note)
  else:
   path=Path(args.home)/'topics.json';out=read(path) if path.exists() else {'topics':[],'feedback':[]}
  print(json.dumps(out,ensure_ascii=False,indent=2))
 except Stop as e:print(json.dumps({'error':str(e)},ensure_ascii=False));return 2
 except Exception:print(json.dumps({'error':'invalid_local_input_or_io_error'}));return 2
 return 0
if __name__=='__main__':sys.exit(main())
