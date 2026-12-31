/*
 * Matched-size ablation. Reference and sweep are the unmodified solvers.
 * Direct uses the same two tables and first-edge recurrence as the sweep,
 * but explicitly tests every left endpoint for each ancestor query.
 * Build and run from the project root. Standard output is CSV.
 */
#include "../src/solvers.hpp"
#include "../src/interpolate.hpp"
#include <array>
#include <chrono>
#include <functional>

using namespace mt;
namespace {
// Arguments in this experiment have equal sizes. We keep the left lists
// and loop order of batched() to isolate the cost of answering the queries.
Answer direct(const Tree& a, const Tree& b) {
    const int n=a.n, m=b.n;
    const auto cells=checkedProduct(n,m,25000000);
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
    for(int p=n-1;p>=0;--p){
        for(int u:a.kids[p]){
            for(int y=1;y<m;++y){
                for(int v=y;v;v=b.par[v]){
                    const I right=b.d[y]-b.d[b.par[v]];
                    const auto j=index(u,v);
                    I best=W[j]; int winner=-1;
                    for(int x:sub[u]){
                        I candidate=F[index(x,y)]+std::min(a.d[x]-a.d[p],right);
                        if(candidate>best){best=candidate;winner=x;}
                    }
                    if(winner!=-1){W[j]=best;endpoint[j]={winner,y};}
                }
            }
        }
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

// Peel off s single leaves before splitting the remaining leaves evenly.
// Changing s preserves vertex count and gives the same two weight rules
// as the main experiments (s=0: balanced, s=L-2: comb).
Tree family(int leaves,int s,int variant) {
    std::vector<int> p{-1}; std::vector<I> w{0};
    std::function<void(int,int,int)> visit=[&](int parent,int k,int remaining){
        int x=int(p.size()); p.push_back(parent);
        w.push_back(1+(17*x+5*k+variant*(7*x+3))%31);
        if(k==1) return;
        int left=remaining?1:k/2;
        visit(x,left,0); visit(x,k-left,std::max(0,remaining-1));
    };
    visit(0,leaves,s);
    return Tree(p,w);
}

void measure(int leaves,int peel){
    Tree a=family(leaves,peel,0),b=family(leaves,peel,1);
    using Solver=Answer(*)(const Tree&,const Tree&);
    Solver solvers[]={reference,direct,batched};
    const int height=*std::max_element(a.depth.begin(),a.depth.end());
    const int batch=leaves<=4?400:(leaves<=8?100:(leaves<=16?10:1));
    using Clock=std::chrono::steady_clock;
    I expected=-1;
    std::array<int,3> order{0,1,2};
    for(int rep=0;rep<=12;++rep){
        double times[3]={};
        for(int which:order){
            for(int j=0;j<batch;++j){
                auto start=Clock::now();
                auto answer=solvers[which](a,b);
                auto frame=interpolate(a,b,answer,0.5);
                auto stop=Clock::now();
                times[which]+=std::chrono::duration<double,std::milli>(stop-start).count()/batch;
                require(!frame.length.empty(),"empty midpoint");
                verify(a,b,answer);
                if(expected<0) expected=answer.cost;
                require(answer.cost==expected,"ablation cost mismatch");
            }
        }
        if(!rep) continue;
        std::cout<<a.n<<','<<peel<<','<<height<<','<<a.ancestors<<','<<rep<<','<<batch<<','
                 <<order[0]<<order[1]<<order[2]<<','<<expected<<','<<std::fixed
                 <<std::setprecision(8)<<times[0]<<','<<times[1]<<','<<times[2]<<'\n';
        std::next_permutation(order.begin(),order.end());
    }
    std::cout.flush();
}
}
int main() try {
    std::cout<<"n,peel,height,A,rep,batch,order,distance,ref_ms,direct_ms,sweep_ms\n";
    for(int k:{2,4,8,16,32}) measure(k,0);
    for(int peel:{0,4,8,16,24,32,48,62}) measure(64,peel);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n'; return 1;
}
