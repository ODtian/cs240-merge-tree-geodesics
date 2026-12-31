#pragma once
#include "tree.hpp"
namespace mt {

// Reference: Wetzels & Garth 2022, Algorithm 1. Allocate just the valid
// ancestor/descendant pairs, not a rectangular n*height table with holes.
inline Answer reference(const Tree& a,const Tree& b) {
    auto offset=[](const Tree& t) {
        std::vector<std::size_t> o(t.n);
        for(int i=1;i<t.n;i++) o[i]=o[i-1]+t.depth[i-1];
        return o;
    };
    auto oa=offset(a),ob=offset(b);
    std::size_t cells=checkedProduct(a.ancestors,b.ancestors,150000000);
    std::vector<I> tab(cells);
    auto at=[&](int p,int x,int q,int y)->I&{
        return tab[(oa[x]+a.depth[p])*b.ancestors+ob[y]+b.depth[q]];
    };
    // At (x,y), either extend one incoming path and pay for all its
    // side branches, or close both and assign the child subtrees.
    auto saving=[&](int u,int v) {
        return a.branch(u)+b.branch(v)-at(a.par[u],u,b.par[v],v);
    };
    auto step=[&](int p,int x,int q,int y,Pair* extension){
        I best=INF;
        Pair ext{-1,-1};
        if(a.leaf(x)==b.leaf(y)) {
            best=std::abs((a.d[x]-a.d[p])-(b.d[y]-b.d[q]))
                 +a.below[x]+b.below[y]-assign(a.kids[x],b.kids[y],saving);
        }
        for(int u:a.kids[x]){
            I val=at(p,u,q,y)+a.below[x]-a.branch(u);
            if(val<best){best=val;ext={u,y};}
        }
        for(int v:b.kids[y]){
            I val=at(p,x,q,v)+b.below[y]-b.branch(v);
            if(val<best){best=val;ext={x,v};}
        }
        if(extension) *extension=ext;
        return best;
    };
    for(int x=a.n-1;x>0;--x)
        for(int y=b.n-1;y>0;--y)
            for(int p=a.par[x];p>=0;p=a.par[p])
                for(int q=b.par[y];q>=0;q=b.par[q])
                    at(p,x,q,y)=step(p,x,q,y,nullptr);

    Answer out{at(0,1,0,1),{},cells};
    std::vector<Path> tasks{{0,1,0,1}};
    while(!tasks.empty()){
        auto [p,x,q,y]=tasks.back(); tasks.pop_back();
        while(true){
            Pair ext;
            step(p,x,q,y,&ext);
            if(ext.first<0) break;
            std::tie(x,y)=ext;
        }
        out.paths.push_back({p,x,q,y});
        std::vector<Pair> next;
        assign(a.kids[x],b.kids[y],saving,&next);
        for(auto [u,v]:next) tasks.push_back({x,u,y,v});
    }
    return out;
}

// The project algorithm. Left tree is the smaller one so all its sorted
// subtree lists together fit within O(n*m), even on a comb.
inline Answer batched(const Tree& a,const Tree& b) {
    if(a.n>b.n){
        Answer out=batched(b,a);
        for(auto& z:out.paths){std::swap(z.p,z.q);std::swap(z.x,z.y);}
        return out;
    }
    const int n=a.n,m=b.n;
    auto cells=checkedProduct(n,m,25000000);
    auto index=[m](int u,int v){return std::size_t(u)*m+v;};
    std::vector<I> F(cells),W(cells);
    std::vector<Pair> endpoint(cells);
    auto weight=[&](int u,int v){return W[index(u,v)];};
    std::vector<int> order(n);
    std::iota(order.begin(),order.end(),0);
    std::sort(order.begin(),order.end(),[&](int x,int z){
        return a.d[x]!=a.d[z]?a.d[x]<a.d[z]:x<z;
    });
    std::vector<std::vector<int>> sub(n);
    for(int x:order) for(int u=x;u;u=a.par[u]) sub[u].push_back(x);
    std::vector<int> suffix(n);
    for(int p=n-1;p>=0;--p){
        for(int u:a.kids[p]){
            const auto& list=sub[u];
            const int k=int(list.size());
            for(int y=1;y<m;++y){
                auto score=[&](int x){return F[index(x,y)];};
                // suffix[i] attains max F(x,y) over the unpassed x.
                for(int i=k-1;i>=0;--i)
                    suffix[i]=(i==k-1 || score(list[i])>=score(suffix[i+1]))
                                 ?list[i]:suffix[i+1];
                I prefix=-1;
                int arg=-1,i=0;
                // v is the first child used on the path q -> y.
                for(int v=y;v;v=b.par[v]){
                    int q=b.par[v]; I len=b.d[y]-b.d[q];
                    while(i<k && a.d[list[i]]-a.d[p]<=len) {
                        int x=list[i++]; I z=score(x)+a.d[x]-a.d[p];
                        if(z>prefix){prefix=z;arg=x;}
                    }
                    I value=prefix; int winner=arg;
                    if(i<k && score(suffix[i])+len>value){
                        winner=suffix[i]; value=score(winner)+len;
                    }
                    auto j=index(u,v);
                    if(value>W[j]){W[j]=value;endpoint[j]={winner,y};}
                }
            }
        }
        // All y have contributed before we finalize this row.
        for(int q=0;q<m;++q) F[index(p,q)]=assign(a.kids[p],b.kids[q],weight);
    }
    Answer out{a.below[0]+b.below[0]-2*F[0],{},2*cells};
    std::vector<Pair> tasks{{0,0}};
    while(!tasks.empty()){
        auto [p,q]=tasks.back();tasks.pop_back();
        std::vector<Pair> next;
        assign(a.kids[p],b.kids[q],weight,&next);
        for(auto [u,v]:next){
            auto [x,y]=endpoint[index(u,v)];
            // A leaf/internal tie may end early. Extending the other side
            // to a leaf cannot reduce the saving, and consumes no other path.
            if(a.leaf(x)||b.leaf(y)){
                while(!a.leaf(x)) x=a.kids[x].front();
                while(!b.leaf(y)) y=b.kids[y].front();
            }
            out.paths.push_back({p,x,q,y});
            tasks.emplace_back(x,y);
        }
    }
    return out;
}
} // namespace mt
