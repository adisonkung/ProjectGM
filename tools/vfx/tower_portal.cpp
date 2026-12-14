// From the repository root, render the procedural vortex into an 8 x 8 atlas.
// g++ -O3 tools/vfx/tower_portal.cpp -o /tmp/tower_portal
// Run for each palette (normal uses portal.webp, others use portal-boss.webp or portal-nightmare.webp).
// /tmp/tower_portal normal | ffmpeg -y -f rawvideo -pix_fmt rgba -s 3072x3072 -i - -frames:v 1 -c:v libwebp -quality 86 public/ui/tower/portal.webp
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
using namespace std;
constexpr int N=384,M=512;
constexpr float tau=6.2831853f;
using u8=unsigned char;
float R[N*N], A[N*N], Spiral[N*N],LogR[N*N],Noise[M*M];
u8 img[8*N*8*N*4];
inline float sat(float a) {return max(0.f,min(1.f,a));}
inline float ss(float x) {x=sat(x);return x*x*(3-2*x);}
inline float lerp(float a,float b,float t){return a+(b-a)*t;}
inline float n(float a,float b) {
 a+=2048;b+=2048;
 int u=(int)a,v=(int)b;
 float dx=ss(a-u),dy=ss(b-v);
 int ua=u&511,ub=(u+1)&511,va=(v&511)*M,vb=((v+1)&511)*M;
 return lerp(lerp(Noise[va+ua],Noise[va+ub],dx),lerp(Noise[vb+ua],Noise[vb+ub],dx),dy);
}
inline float cloud(float x,float y){
 return n(x,y)*.52+n(x*2,y*2)*.26+n(x*4,y*4)*.14+n(x*8,y*8)*.08;
}
inline float peak(float x){return 1.f/(1.f+x*x);}
inline int b(float x){return (int)(255*sat(x));}
int main(int argc, char** argv){
 const char* mode = argc > 1 ? argv[1] : "normal";
 bool boss = !strcmp(mode, "boss"), nightmare = !strcmp(mode, "nightmare");
 if (!boss && !nightmare && strcmp(mode, "normal")) return 1;
 srand(459);for(float &v:Noise)v=rand()/(float)RAND_MAX-.5f;
 for(int i=0;i<N*N;i++){
   float x=(2.f*(i%N)+1-N)/N,y=(2.f*(i/N)+1-N)/N;
   R[i]=sqrtf(x*x+y*y); A[i]=atan2f(y,x);
   LogR[i]=logf(R[i]+.025f);Spiral[i]=A[i]+2.85f*R[i]+.52f*LogR[i];
 }
 constexpr int start=4, end=start+63;
 for(int f=start;f<=end;f++){
  float t=f/48.f;
  float dive=ss((t-.84f)/.74f);
  for(int i=0;i<N*N;i++) {
   float r=R[i]; if(r>=1)continue;
   float a=Spiral[i] - t*1.54f - dive*1.10f + .26f*sinf(LogR[i]*4-t*5.3f);
   float d=LogR[i]-t*.78f-dive*1.7f;
   float u=cosf(a),v=sinf(a);
   float dust=cloud(3.5f*u+2.2f*d,3.5f*v+3.4f*d);
   float fil=cloud(14*u+3*d,14*v+2*d);
   float w=a+dust*.46f+.084f*fil;
   float q=sinf(1.5f*w);
   float fire=.64f*peak(q*4.4f)+.19f*peak((q+.17f)*13)+.23f*peak((q-.32f)*19);
   fire+=(.52f+.5f*dust)*peak((q+.02f*fil)*28);
   float turbulence=cloud(u*40+10*d,v*40+14*d);
   float nebula=sat(.43f+1.22f*dust+.63f*fil+.22f*turbulence);
   float halo=peak(r*4),hot=peak(r*22),endlight=peak((r-.89f)*21);
   float gold=ss((cosf(w-.45f)-.27f)*2.2f);
   float threads=fire*(1.17f+fil*2.2f+turbulence*1.39f)+.12f*peak(45*sinf(w*6+.34f*fil));
   float red=.065f+.28f*nebula+threads*(.38f+1.17f*gold)+halo*.73f+hot*2.9f+.62f*endlight;
   float green=.043f+.21f*nebula+threads*(.78f+.28f*gold)+halo*.45f+hot*2.4f+.56f*endlight;
   float blue=.20f+nebula*.88f+threads*(1.75f-1.42f*gold)+halo*.47f+hot*1.4f+.9f*endlight;
   if (boss || nightmare) {
     // The iris, outer rim and streaks are part of the sprite. Keep the painted tower neutral.
     float iris = ss((r-.105f)/.14f);
     float edge = peak((r-.176f)*52);
     float shade = nebula*nebula;
     float energy = max(0.f,threads)*(.71f+.45f*nebula);
     float core = peak((r-.115f)*21);
     float shine = (.45f*endlight + energy + .26f*edge)*iris;
     float glint = peak(q*26)*(.48f+.52f*gold)*iris;
     if (boss) {
       red   = .014f + iris*(.23f*shade+.10f*core) + shine*(.57f+.23f*gold) + .58f*glint;
       green = .002f + iris*.042f*shade + .15f*shine + .55f*glint;
       blue  = .044f + iris*(.52f*shade+.22f*core) + 1.14f*shine + .56f*glint;
     } else {
       red   = .09f + iris*(.40f*shade+.25f*core) + 1.17f*shine + .57f*glint;
       green = .008f + iris*.032f*shade + shine*(.13f+.19f*gold) + .58f*glint;
       blue  = .027f + iris*.13f*shade + .125f*shine + .36f*glint;
     }
   }
   int col=(f-start)%8, row=(f-start)/8;
   int k=((row*N+i/N)*8*N+col*N+i%N)*4;
   img[k]=b(red);img[k+1]=b(green);img[k+2]=b(blue);img[k+3]=b(ss((1-r)/.12f));
  }
 }
 return fwrite(img,1,sizeof(img),stdout)==sizeof(img) ? 0 : 1;
}
