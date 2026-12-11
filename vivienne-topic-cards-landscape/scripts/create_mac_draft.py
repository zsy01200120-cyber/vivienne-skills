#!/usr/bin/env python3
import argparse,importlib.util,json,plistlib,shutil,sys
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('--bridge-root',required=True,type=Path);p.add_argument('--app',required=True,type=Path);p.add_argument('--cover',type=Path);p.add_argument('--register',action='store_true');a=p.parse_args()
 if not (a.bridge_root/'bridge.py').is_file():p.error('A compatible bridge.py backend is required.')
 for root in [a.bridge_root,a.bridge_root/'vendor']:sys.path.insert(0,str(root.resolve()))
 import bridge
 bridge.ensure_idle()
 script=Path(__file__).with_name('create_jianying_draft.py');spec=importlib.util.spec_from_file_location('packager',script);m=importlib.util.module_from_spec(spec);sys.modules['packager']=m;spec.loader.exec_module(m)
 m.jianying_processes=lambda: (bridge.ensure_idle() or [])
 version=plistlib.loads((a.app/'Contents/Info.plist').read_bytes())['CFBundleShortVersionString']
 report=m.generate(m.load_config(a.config));draft=Path(report['draft_dir']);data=json.loads((draft/'draft_content.json').read_text())
 for key in ['platform','last_modified_platform']:data[key]={'app_id':3704,'app_source':'lv','app_version':version,'os':'mac'}
 for name in ['draft_content.json','draft_info.json']:(draft/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
 if a.cover:shutil.copy2(a.cover,draft/'draft_cover.png')
 report['mac_app_version']=version;report['native_verified']=False
 if a.register:report['registration']=bridge.publish(draft)
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
