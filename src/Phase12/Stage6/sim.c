#include <stdint.h>
#include <math.h>
#include <stdlib.h>
typedef uint64_t U;
static inline double draw(U *s){
 U x=(*s+=0x9e3779b97f4a7c15ULL);
 x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
 x=(x^(x>>27))*0x94d049bb133111ebULL;
 return ((x^(x>>31))>>11)*0x1p-53;
}
int done(int w,int l,int target,int cap){
 return w>=target && (!cap||w>=cap||w-l>=2);
}
int starter(int first,int set,int leg){return first^(set&1)^(leg&1);}
static inline int pick(double *p,double u){
 int a=0,b=180;
 while(a<b){int m=(a+b)/2;if(p[m]<=u)a=m+1;else b=m;}
 return a;
}
// rows of histograms indexed by score. Exposure following first visit includes only later core visits.
void tally(U *d,int r,int y,int opening,int first,int prev,int future){
 #define H(k,v) d[(k)*502+(v)]++
 H(0,r);if(y==180)H(1,r);
 if(r>170&&r-y<=170)H(2,r-y);
 if(y==r)H(3,r);
 if(r<=170&&y!=r){H(4,r-y);if(prev)H(5,r);}
 if(opening&&r>210)H(6,y);
 if(first)H(7+(y==180),future);
 if(y==0)H(9,r);
 if(r<=170&&prev)H(10,r);
 if(r<=170&&y!=r)H(11,r);
 if(r>210)H(12,y);
 if(r>170&&r-y<=170)H(13,r);
 if(r<=170&&y!=r&&r!=159&&r!=162&&r!=163&&r!=165&&r!=166&&r!=168&&r!=169)H(14,r-y);
}
int run(int n,U seed,int target,int st,int cap,int old,double *cdf,double *prob,unsigned char *ok,int *out,U *d){
 if(target<1||st<0||(cap&&(!st||cap<target))||target>25||st>8||cap>10)return -1;
 for(int j=0;j<n;j++){
 int *a=out+18*j;int first=a[0]=draw(&seed)<.5,sets=0,legs=0;
 do{
 int w[2]={0},k=0,dec=st&&sets==2*st-2?cap:0;
 while(1){
 int u=starter(first,sets,k),r[2]={501,501},f[2]={-1,-1},core[2]={0},prev[2]={0};
 if(legs>=160)return -2;
 for(int t=1;;t++,u^=1){
 if(t>512)return -3;
 int b=r[u],y;
 double z=draw(&seed);
 if(old&&b>210){
 int g=(b>250)+(b>310)+(b>400);
 double p=prob[((u*160+legs)*10+(t>10?8+((t-1)&1):t-1))*4+g];
 if(z<p)y=180;else y=pick(cdf+(u*502+b)*181,(z-p)/(1-p));
 }else y=pick(cdf+(((!old&&legs==0)*2+u)*502+b)*181,z);
 if(!ok[b*181+y])return -4;
 if(f[u]<0)f[u]=y;
 a[2+u]+=y==180;a[4+u]+=b>210;core[u]+=b>210;a[6+u]++;
 a[8+u]+=(b>210&&y==180);a[10+u]+=b<=170;
 tally(d,b,y,legs==0,0,prev[u],0);prev[u]=b<=170;
 r[u]-=y;
 if(!r[u])break;
 }
 for(int i=0;i<2;i++){if(f[i]<0||core[i]<1||core[i]>502)return -5;d[(7+(f[i]==180))*502+core[i]-1]++;}
 k++;legs++;w[u]++;a[12+u]++;
 if(done(w[u],w[1-u],target,dec)){a[1]=u;if(st){sets++;a[14+u]++;}break;}
 }
 }while(st&&a[14]<st&&a[15]<st);
 a[16]=legs;a[17]=sets;
 }
 return 0;
}
