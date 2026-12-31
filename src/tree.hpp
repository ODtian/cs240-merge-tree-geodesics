#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace mt {
using I = std::int64_t;
using Pair = std::pair<int,int>;
constexpr I INF = I(1) << 60;
inline void require(bool ok, const std::string& message) {
    if (!ok) throw std::runtime_error(message);
}

// Parent indices are strictly smaller than child indices. Edge i ends at i.
// The artificial root 0 has one child; other non-leaves have at least two.
struct Tree {
    int n;
    std::vector<int> par, depth;
    std::vector<I> len, d, below;
    std::vector<std::vector<int>> kids;
    std::size_t ancestors=0;
    Tree(std::vector<int> p, std::vector<I> w)
        : n(int(p.size())), par(std::move(p)), depth(n), len(std::move(w)),
          d(n), below(n), kids(n) {
        require(n>=2 && int(len.size())==n && par[0]==-1 && len[0]==0, "invalid root");
        I total=0;
        for(int x=1;x<n;++x) {
            int p0=par[x];
            require(p0>=0 && p0<x, "expected 0 <= parent < node");
            require(len[x]>0 && len[x]<=1000000000-total, "edge length or total out of bounds");
            total+=len[x];
            kids[p0].push_back(x);
            d[x]=d[p0]+len[x]; depth[x]=depth[p0]+1; ancestors+=depth[x];
        }
        require(kids[0].size()==1,"root must have one child");
        for(int x=n-1;x>=1;--x) {
            require(kids[x].size()!=1,"non-root unary node");
            below[par[x]]+=len[x]+below[x];
        }
    }
    I branch(int child) const { return len[child]+below[child]; }
    bool leaf(int x) const { return kids[x].empty(); }
    // Incoming path, represented by its edges in root-to-leaf order.
    std::vector<int> edges(int p,int x) const {
        require(p>=0 && x<n && x>p,"bad path endpoints");
        std::vector<int> r;
        for(;x>p;x=par[x]) r.push_back(x);
        require(x==p,"start is not an ancestor");
        std::reverse(r.begin(),r.end());
        return r;
    }
};
inline Tree readTree(const std::string& name) {
    std::ifstream in(name);
    int n=0;
    require(bool(in>>n) && n>=2 && n<=1000000,"bad file or node count: "+name);
    std::vector<int> p(n,-1); std::vector<I> w(n);
    for(int x=1;x<n;++x) require(bool(in>>p[x]>>w[x]),"incomplete tree: "+name);
    std::string extra; require(!(in>>extra),"extra input: "+name);
    return Tree(std::move(p),std::move(w));
}

struct Path { int p,x,q,y; }; // p -> x matched with q -> y
struct Answer { I cost=0; std::vector<Path> paths; std::size_t cells=0; };

// Check the returned certificate directly using paid lengths, not savings.
inline I verify(const Tree& a,const Tree& b,const Answer& out) {
    std::vector<int> target(a.n,-1),source(b.n,-1),left(a.n),right(b.n);
    target[0]=source[0]=0;
    I cost=0;
    for(auto [p,x,q,y]:out.paths) {
        auto la=a.edges(p,x),lb=b.edges(q,y);
        require(target[p]==q && source[q]==p,"unattached path");
        for(int u:la) require(++left[u]==1,"left edge used twice");
        for(int v:lb) require(++right[v]==1,"right edge used twice");
        target[x]=y; source[y]=x;
        cost+=std::abs((a.d[x]-a.d[p])-(b.d[y]-b.d[q]));
    }
    for(int x=1;x<a.n;++x) if(!left[x]) cost+=a.len[x];
    for(int y=1;y<b.n;++y) if(!right[y]) cost+=b.len[y];
    require(out.cost==cost,"certificate cost mismatch");
    return cost;
}

// Maximum weight child assignment. Positive weights allow saturating the
// smaller side. Binary cases are unrolled; larger degrees use rectangular
// Hungarian with the smaller side as rows. Indices returned are node IDs.
template<class Weight>
I assign(const std::vector<int>& a,const std::vector<int>& b,Weight w,
         std::vector<Pair>* chosen=nullptr) {
    if(a.empty() || b.empty()) return 0;
    if(a.size()==1 && b.size()==1) {
        if(chosen) chosen->emplace_back(a[0],b[0]);
        return w(a[0],b[0]);
    }
    if(a.size()==2 && b.size()==2) {
        I straight=w(a[0],b[0])+w(a[1],b[1]);
        I cross=w(a[0],b[1])+w(a[1],b[0]);
        if(chosen){
            int j=cross>straight;
            chosen->emplace_back(a[0],b[j]); chosen->emplace_back(a[1],b[1-j]);
        }
        return std::max(straight,cross);
    }
    bool flip=a.size()>b.size();
    int r=int(std::min(a.size(),b.size())), c=int(std::max(a.size(),b.size()));
    auto item=[&](int i,int j){return flip?Pair{a[j-1],b[i-1]}:Pair{a[i-1],b[j-1]};};
    std::vector<I> u(r+1),v(c+1),slack(c+1);
    std::vector<int> match(c+1),prev(c+1);
    std::vector<char> used(c+1);
    for(int i=1;i<=r;++i) {
        match[0]=i;
        int col=0;
        std::fill(slack.begin(),slack.end(),INF);
        std::fill(used.begin(),used.end(),0);
        do {
            used[col]=1;
            int row=match[col],next=0; I delta=INF;
            for(int j=1;j<=c;++j) if(!used[j]) {
                auto [x,y]=item(row,j);
                I cur=-w(x,y)-u[row]-v[j];
                if(cur<slack[j]) {slack[j]=cur;prev[j]=col;}
                if(slack[j]<delta){delta=slack[j];next=j;}
            }
            for(int j=0;j<=c;++j){
                if(used[j]) {u[match[j]]+=delta;v[j]-=delta;}
                else slack[j]-=delta;
            }
            col=next;
        } while(match[col]!=0);
        do {int j=prev[col];match[col]=match[j];col=j;} while(col!=0);
    }
    I value=0;
    for(int j=1;j<=c;++j) if(match[j]) {
        auto [x,y]=item(match[j],j); value+=w(x,y);
        if(chosen) chosen->emplace_back(x,y);
    }
    return value;
}

// Bound large allocations before multiplying untrusted input sizes.
inline std::size_t checkedProduct(std::size_t n,std::size_t m,std::size_t cap) {
    if(n && m>cap/n) throw std::runtime_error("table exceeds allocation limit");
    return n*m;
}
} // namespace mt
