// Feed only validated parameters from replace.py. Planar 8-bit limited-range YUV.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace std;
using Byte = unsigned char;
struct Box { int x,y,w,h; };
struct Key { int frame,x,y; float gain; };
struct Protect { int start,end; Box box; int lo,hi; vector<Byte> matte; };

float smooth(float a,float b,float x){
    float t=clamp((x-a)/(b-a),0.f,1.f);
    return t*t*(3-2*t);
}
void blur(vector<float>& a,int w,int h,int r){
    vector<float> b(a.size());
    for(int y=0;y<h;y++){
        double s=0;
        for(int x=-r;x<w;x++){
            if(x+r<w)s+=a[y*w+x+r];
            if(x>r)s-=a[y*w+x-r-1];
            if(x>=0)b[y*w+x]=s/(2*r+1);
        }
    }
    for(int x=0;x<w;x++){
        double s=0;
        for(int y=-r;y<h;y++){
            if(y+r<h)s+=b[(y+r)*w+x];
            if(y>r)s-=b[(y-r-1)*w+x];
            if(y>=0)a[y*w+x]=s/(2*r+1);
        }
    }
}
int main(){
    ifstream cfg("params");
    int W,H,w,h,begin,end,from,total,dx,dy,nk,np;
    float strength,shade,reference;
    Box sample;
    cfg>>W>>H>>w>>h>>begin>>end>>from>>total>>dx>>dy>>strength>>shade;
    cfg>>sample.x>>sample.y>>sample.w>>sample.h>>reference>>nk>>np;
    if(!cfg)return 1;
    vector<Key> keys(nk);
    for(auto& k:keys)cfg>>k.frame>>k.x>>k.y>>k.gain;
    vector<Protect> zones(np);
    for(auto& z:zones){
        auto& b=z.box;
        cfg>>z.start>>z.end>>b.x>>b.y>>b.w>>b.h>>z.lo>>z.hi;
    }
    if(!cfg)return 2;
    int P=W*H,S=w*h;
    vector<Byte> frame(P*3/2),art(4*S);
    if(!ifstream("layer",ios::binary).read((char*)art.data(),art.size()))return 3;
    vector<float> shadow(S),light(S);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int k=y*w+x;
        float u=float(x)/w,v=float(y)/h;
        float edge=smooth(.01,.3,u)*(1-smooth(.65,.93,u)),top=1-smooth(.32,.92,v);
        light[k]=1-shade*(1-(.32+.34*edge+.18*top+.16*top*edge));
        shadow[k]=art[3*S+k]/255.f;
    }
    if(strength>0)for(int i=0;i<3;i++)blur(shadow,w,h,max(1,min(w,h)/36));
    int next=1;
    for(int n=from;n<total;n++){
        if(fread(frame.data(),1,frame.size(),stdin)!=frame.size())return 4;
        if(n>=begin && n<end){
            while(next<nk && keys[next].frame<=n)next++;
            Key a=keys[next-1],b=keys[min(nk-1,next)];
            float t=float(n-a.frame)/max(1,b.frame-a.frame);
            int X=round(a.x+(b.x-a.x)*t),Y=round(a.y+(b.y-a.y)*t);
            float gain=a.gain+(b.gain-a.gain)*t;
            if(reference>0){
                double sum=0;
                for(int j=0;j<sample.h;j++)for(int i=0;i<sample.w;i++)
                    sum+=frame[(sample.y+j)*W+sample.x+i]-16;
                gain*=clamp(float(sum/(sample.w*sample.h*reference)),0.f,1.1f);
            }
            for(auto& z:zones)if(n==z.start && z.hi>0){
                auto r=z.box;
                z.matte.resize(r.w*r.h);
                for(int j=0;j<r.h;j++)for(int i=0;i<r.w;i++)
                    z.matte[j*r.w+i]=frame[(r.y+j)*W+r.x+i];
            }
            for(int c=0;c<3;c++){
                int q=c?2:1,neutral=c?128:16,base=c?P+(c-1)*P/4:0;
                for(int y=max(0,Y/q*q);y<min(H,Y+h);y+=q)
                for(int x=max(0,X/q*q);x<min(W,X+w);x+=q){
                    int i=x-X,j=y-Y;
                    if(i<0||j<0)continue;
                    int k=j*w+i;
                    float alpha=art[3*S+k]/255.f;
                    if(c && i+1<w && j+1<h)
                        alpha=(art[3*S+k]+art[3*S+k+1]+art[3*S+k+w]+art[3*S+k+w+1])/1020.f;
                    int sx=i-dx,sy=j-dy;
                    float dark=0;
                    if(sx>=0 && sx<w && sy>=0 && sy<h)
                        dark=strength*shadow[sy*w+sx]*smooth(.15,.62,float(j)/h);
                    if(!alpha && !dark)continue;
                    Byte& orig=frame[base+(y/q)*(W/q)+x/q];
                    float value=neutral+(orig-neutral)*(1-dark)*(1-alpha)
                              +(art[c*S+k]-neutral)*gain*light[k]*alpha;
                    for(auto& z:zones)if(n>=z.start && n<z.end){
                        int u=x-z.box.x,v=y-z.box.y;
                        if(u<0||u>=z.box.w||v<0||v>=z.box.h)continue;
                        if(!z.hi){value=orig;break;}
                        float f=smooth(z.lo,z.hi,z.matte[v*z.box.w+u]);
                        value=value*(1-f)+(c?128:235)*f;
                    }
                    orig=clamp(int(round(value)),16,c?240:235);
                }
            }
        }
        if(fwrite(frame.data(),1,frame.size(),stdout)!=frame.size())return 5;
    }
    return 0;
}
