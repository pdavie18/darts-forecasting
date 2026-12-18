"""Generate the Phase 15.4A observation hook from the unchanged native loop."""
from pathlib import Path
def observe(folder):
 src=(folder/'sim.c').read_text()
 assert src.count('if(f[u]<0)f[u]=y;')==1
 code=src.replace('int run(int n','int record(int *log,int *pos,int n').replace('if(f[u]<0)f[u]=y;', '''if(j==0){
 if(*pos>=81920)return -6;
 int *row=log+8*(*pos)++;
 row[0]=j;row[1]=sets+1;row[2]=legs+1;row[3]=k+1;row[4]=t;row[5]=u;row[6]=b;row[7]=y;
 }
 if(f[u]<0)f[u]=y;''')
 (folder/'observe.c').write_text(code)
