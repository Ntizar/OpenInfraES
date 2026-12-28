// g++ -O3 -std=c++17 red.cpp -o red && ./red
#include <bits/stdc++.h>
using namespace std;
struct P{long long id;int x,y;};
struct E{int end,next;float sec,km;};
struct N{int x,y,head=-1,root=-1;};
vector<N> n; vector<E> edges;
int root(int i){return n[i].root<0?i:n[i].root=root(n[i].root);}
void join(int a,int b){a=root(a);b=root(b);if(a==b)return;if(n[a].root>n[b].root)swap(a,b);n[a].root+=n[b].root;n[b].root=a;}
double dist(int x,int y,int i){return hypot((double(x)-n[i].x)*cos((y+n[i].y)*M_PI/36e8),double(y)-n[i].y)*1.11195e-5;}
void linkto(int a,int b,float t,float d){edges.push_back({b,n[a].head,t,d});n[a].head=edges.size()-1;}
int main(){
 ifstream in("ways.bin",ios::binary);if(!in)return 1;
 n.reserve(24000000);edges.reserve(52000000);
 {unordered_map<long long,int> ids;ids.reserve(23000000);
 int h[3];while(in.read((char*)h,12)){
 int prev=-1;for(int z=0;z<h[0];z++){P p;if(!in.read((char*)&p,16))return 2;
 auto [it,ok]=ids.emplace(p.id,n.size());if(ok)n.push_back({p.x,p.y});int j=it->second;
 if(prev>=0){double d=dist(p.x,p.y,prev);join(prev,j);linkto(prev,j,d*3600/h[1],d);if(!h[2])linkto(j,prev,d*3600/h[1],d);}
 prev=j;}}}
 cerr<<n.size()<<" nodes "<<edges.size()<<" arcs\n";
 int big=0;for(int i=0;i<(int)n.size();i++)if(n[i].root<n[big].root)big=i;
 const int unit=200000;
 auto key=[](int u,int v){return u*10000+v;};
 unordered_map<int,vector<int>> grid;
 for(int i=0;i<(int)n.size();i++)if(root(i)==big&&n[i].head!=-1)grid[key(floor(double(n[i].x)/unit),n[i].y/unit)].push_back(i);
 ifstream f("points.txt");ofstream log("snap.txt");int m;f>>m;
 vector<int> node;vector<double> snap;unordered_map<int,vector<int>> targets;
 double lon,lat;while(f>>lon>>lat){
 int x=round(lon*1e7),y=round(lat*1e7),a=floor(double(x)/unit),b=y/unit;
 double best=1e9;int id=-1;
 for(int r=0;r<=60&&r*1.5<best;r++)
 for(int u=-r;u<=r;u++)for(int v=-r;v<=r;v++)if(max(abs(u),abs(v))==r){
 auto it=grid.find(key(a+u,b+v));if(it!=grid.end())for(int i:it->second){double d=dist(x,y,i);if(d<best){best=d;id=i;}}}
 if(id<0)return 3;
 targets[id].push_back(node.size());node.push_back(id);snap.push_back(best);log<<best<<"\n";
 }
 log.close();grid.clear();
 vector<int> has(n.size(),0);for(auto &a:targets)has[a.first]=1;
 vector<float> d(n.size(),1e30),km(n.size());vector<int> touched;
 ofstream out("routes.txt");
 for(int h=0;h<m;h++){
 if(h%500==0)cerr<<h<<endl;
 using Q=pair<float,int>;priority_queue<Q,vector<Q>,greater<Q>> q;
 int start=node[h];d[start]=snap[h]*144;km[start]=snap[h];touched.push_back(start);q.push({d[start],start});
 vector<tuple<double,int,double>> stations,cand;double first=1e30,second=1e30;
 while(!q.empty()){
 auto [t,i]=q.top();q.pop();if(t>second)break;if(t>d[i])continue;
 if(has[i])for(int j:targets.at(i)){
 double sec=t+snap[j]*144,dis=km[i]+snap[j];
 if(j>=m){stations.emplace_back(sec,j-m,dis);if(sec<first){second=first;first=sec;}else second=min(second,sec);}
 else if(sec<first&&j!=h)cand.emplace_back(sec,j,dis);}
 for(int l=n[i].head;l>=0;l=edges[l].next){auto e=edges[l];int j=e.end;float alt=t+e.sec;
 if(alt<d[j]){if(d[j]>1e29)touched.push_back(j);d[j]=alt;km[j]=km[i]+e.km;q.push({alt,j});}}
 }
 sort(stations.begin(),stations.end());
 if(stations.size()>=2){
 for(int z=0;z<2;z++){auto [t,j,k]=stations[z];out<<h<<" "<<z<<" "<<j<<" "<<t/60<<" "<<k<<"\n";}
 out<<h<<" 2 "<<h<<" 0 0\n";
 for(auto [t,j,k]:cand)if(t<first)out<<h<<" 2 "<<j<<" "<<t/60<<" "<<k<<"\n";}
 for(int i:touched)d[i]=1e30;touched.clear();
 }
}
