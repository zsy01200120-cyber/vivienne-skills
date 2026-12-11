"""Generate SKU-specific shot briefs locally. No network, credits, or account data."""
import argparse,hashlib,json,uuid,re
from pathlib import Path
from PIL import Image, ImageOps
ROOT=Path(__file__).resolve().parents[1]
SCENES=json.loads((ROOT/'references/scenes.json').read_text())
def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def image(src,dest):
    with Image.open(src) as f:
        im=ImageOps.exif_transpose(f).convert('RGB')
        im.save(dest,'PNG')
def directional(text):
    return bool(re.search(r'单肩|斜肩|斜领|斜门襟|不对称|非对称|左右不同|单侧|单袖|斜襟|字母|印字|标语|文字图案|logo|one.shoulder|asymmetr',text,re.I))
def build(sku,garment,styling,mode):
    focus=('商品 '+sku+'。新衣严格按商品参考，'+garment+'。搭配单独参考：'+styling+
           '。保留真实轮廓、衣长、材质色泽和扣位。场景参考中的旧衣、配饰、文字一概不继承。'
           '保持同一位虚构成年东亚女模特、自然黑发、匀称修长的比例，真实摄影，无文字无水印不拼图。')
    if directional(garment):
        focus+='保持实物左右方向和不对称细节，不翻转衣服。'
    plan={}
    def shot(key,refs,body,video=False):
        plan[key]=dict(refs=refs,prompt=body+' '+focus,kind='video' if video else 'image',
                       ratio='3:4' if key in ('angle','A','B') else '9:16')
    shot('03',['product','style03'],'图一决定新款，图二只定人物、拍摄距离、姿势和冷白布光。'+SCENES[2])
    shot('angle',['product','03','styleangle'],'图一锁定商品，图二锁定新造型，图三只借空间、透视、阴影和构图。'
         '手机从左上朝下斜拍，锁骨从左上入画，脸始终在画外，脚在右下，两只鞋尖下留约5%空间。'
         '夜间灰石墙直缝，右上窄条深色落地窗与城市灯点，左前冷白顶光，左下灰地漫反射，阴影向右后，'
         '暗色衣服保留纹理与轮廓，白色不过曝。手在画面一侧自然垂落，衣服无遮挡。')
    for k,act in [('A','右脚跟轻抬，鞋尖向外转再回正，换重心，另一脚前滑小半步收回，交替微屈膝。'),
                  ('B','左腿承重，另一侧膝盖微收，脚腕轻旋，鞋尖点地，双腿交错再分开，换脚点地。')]:
        if k=='B' and mode=='preview':continue
        if re.search('长裤|阔腿|西裤|牛仔裤|直筒裤|拖地裤|trousers|pants',garment,re.I):
            act=('轻微换重心，右脚滑前半步，脚跟落地后左脚收回。' if k=='A' else '左脚向侧方点地，重心移回，另一脚轻转。')+'突出裤脚摆动和自然落脚，保持裤长与裤管宽度，不抬高裤腿，不强求露出鞋面。'
        elif re.search('长裙|及踝|过膝|长款连衣裙|中长裙|maxi|midi',garment,re.I):
            act=('左右轻移重心，小幅转胯再回正。' if k=='A' else '侧向挪半步，缓慢收回。')+'裙摆跟随重心自然摆动，保持真实裙长与遮挡，不掀裙，不强求露出腿或双鞋。'
        shot(k,['angle'],'从首帧第一拍即动，五秒一镜，斜俯拍机位、曝光和构图全程固定。约每0.477秒一次小动作。'+act+
             '从头到尾轻巧自然，重心变化带动衣摆与手腕，足部所在区域始终保留在画内，保持衣物自然遮挡。不要走远、跳跃、转镜、静止或自行翻转。静音。',True)
    if mode=='full':
        for i,scene in enumerate(SCENES,1):
            k=f'{i:02}'
            if k!='03':shot(k,['product','03','style'+k],'图一决定商品，图二锁定本次模特和全套新造型，图三只参考布景、机位、姿势和光影。'+scene)
    return plan
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['sku','garment','styling','product','job']:p.add_argument('--'+key,required=True)
    p.add_argument('--no-mirror',action='store_true')
    p.add_argument('--style',help='Private directory with 03.png, angle.png and other numbered style frames')
    p.add_argument('--mode',choices=['preview','full'],default='preview')
    a=p.parse_args()
    if not all(v.strip() for v in [a.sku,a.garment,a.styling]):p.error('请填写款号、衣服及搭配')
    job=Path(a.job).resolve()
    if job.exists():p.error('已有目录，换用新目录，避免串款或重扣。续做直接使用原目录。')
    plan=build(a.sku,a.garment,a.styling,a.mode)
    files={'product':Path(a.product)}
    for key in plan:
        if key in ('A','B'):continue
        if a.style:
            files['style'+key]=Path(a.style)/(key+'.png')
        else:
            plan[key]['refs'].pop()
            plan[key]['prompt']=plan[key]['prompt'].replace('图二只定人物、拍摄距离、姿势和冷白布光。','').replace('图三只借空间、透视、阴影和构图。','').replace('图三只参考布景、机位、姿势和光影。','')
    for path in files.values():
        with Image.open(path) as im:im.verify()
    for k in ('refs','assets','receipts','edit'): (job/k).mkdir(parents=True,exist_ok=k!='refs')
    for key,path in files.items():image(path,job/'refs'/(key+'.png'))
    ids={k:hashlib.sha256((job/'refs'/(k+'.png')).read_bytes()).hexdigest() for k in files}
    save(job/'plan.json',dict(version='1.0.0',project=str(uuid.uuid4()),mode=a.mode,mirror=not(a.no_mirror or directional(a.garment)),sku=a.sku,garment=a.garment,styling=a.styling,hashes=ids,shots=plan))
    print(job/'plan.json',len(plan),'个分镜任务，尚未联网、提交或扣费')
if __name__=='__main__':main()
