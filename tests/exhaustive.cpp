#include "../src/solvers.hpp"
#include "../src/interpolate.hpp"
#include <cmath>
#include <functional>
#include <sstream>

using namespace mt;
namespace {
struct Branch { int size,weight; std::vector<int> children; };
bool binary(const Tree& t){
    for(auto& c:t.kids) if(c.size()>2) return false;
    return true;
}
// Unordered weighted rooted trees: children are multisets of previously
// generated lower-order branches. A branch includes its incoming edge.
std::vector<Tree> generate(){
    std::vector<Branch> pool;
    for(int k=1;k<=7;++k){
        int end=int(pool.size());
        std::vector<int> cur;
        std::function<void(int,int)> form=[&](int rem,int start){
            if(rem==0){
                if(cur.size()!=1) for(int len:{1,2}) pool.push_back({k,len,cur});
                return;
            }
            for(int j=start;j<end && pool[j].size<=rem;++j){
                cur.push_back(j);form(rem-pool[j].size,j);cur.pop_back();
            }
        };
        form(k-1,0);
    }
    std::vector<Tree> trees;
    for(auto& root:pool){
        std::vector<int> p{-1};std::vector<I> w{0};
        std::function<void(const Branch&,int)> visit=[&](const Branch& e,int parent){
            int id=int(w.size());p.push_back(parent);w.push_back(e.weight);
            for(int c:e.children) visit(pool[c],id);
        };
        visit(root,0);
        Tree t(p,w);
        if(t.n<=7 || binary(t)) trees.push_back(t);
    }
    return trees;
}

// Literal Definition 2 oracle. No subtree matching or savings recurrence.
// Choose a pair of unused paths attached to a preceding endpoint pair;
// left endpoints (ends, not starts) are taken in increasing node ID.
struct Oracle {
    const Tree& a; const Tree& b;
    int target[8]={0,-1,-1,-1,-1,-1,-1,-1};
    int ma[8]={},mb[8]={};
    I best=INF; std::size_t count=0;
    Oracle(const Tree& x,const Tree& y):a(x),b(y){
        for(int i=1;i<a.n;++i) ma[i]=ma[a.par[i]]|(1<<i);
        for(int i=1;i<b.n;++i) mb[i]=mb[b.par[i]]|(1<<i);
        enumerate(1,0,0,0);
    }
    void enumerate(int first,int l,int r,I paid){
        ++count;
        I stop=paid;
        for(int x=1;x<a.n;++x) if(!(l&(1<<x))) stop+=a.len[x];
        for(int y=1;y<b.n;++y) if(!(r&(1<<y))) stop+=b.len[y];
        best=std::min(best,stop);
        for(int x=first;x<a.n;++x) for(int p=a.par[x];p>=0;p=a.par[p]){
            int la=ma[x]^ma[p],q=target[p];
            if((l&la)||q<0) continue;
            for(int y=q+1;y<b.n;++y){
                if(q!=0 && !(mb[y]&(1<<q))) continue;
                int rb=mb[y]^mb[q];
                if(r&rb) continue;
                target[x]=y;
                enumerate(x+1,l|la,r|rb,paid+std::abs((a.d[x]-a.d[p])-(b.d[y]-b.d[q])));
                target[x]=-1;
            }
        }
    }
};
Tree scaled(const Tree& a,I k){
    auto w=a.len;
    for(auto& z:w) z*=k;
    return Tree(a.par,w);
}
void negativeTests(){
    int rejected=0;
    auto bad=[&](auto operation){
        try {operation();}
        catch(const std::runtime_error&){++rejected;}
    };
    bad([]{Tree({-1,0},{0,0});});
    bad([]{Tree({-1,0,1},{0,1,2});});
    bad([]{Tree({-1,1},{0,1});});
    bad([]{Tree({-1,0,0},{0,1,1});});
    bad([]{Tree({-1,0},{0,1000000001});});
    Tree t({-1,0},{0,1});
    bad([&]{verify(t,t,Answer{0,{{0,1,0,1},{0,1,0,1}},0});});
    bad([&]{interpolate(t,t,batched(t,t),1.5);});
    require(rejected==7,"negative tests failed");
}
}
int main() try {
    negativeTests();
    auto trees=generate();
    require(trees.size()==268,"unexpected tree count");
    std::size_t pairs=0,solutions=0,binaryPairs=0,midpoints=0;
    // Path lengths in this family are at most 8. Scale 2*lcm(1,...,8)
    // makes every midpoint edge integral, including normalized breakpoints.
    constexpr I k=1680;
    std::vector<Tree> enlarged;
    for(const auto& a:trees) enlarged.push_back(scaled(a,k));
    for(std::size_t i=0;i<trees.size();++i) for(std::size_t j=0;j<trees.size();++j){
        const auto& a=trees[i];const auto& b=trees[j];
        Oracle oracle(a,b);
        auto ref=reference(a,b),fast=batched(a,b);
        verify(a,b,ref);verify(a,b,fast);
        require(ref.cost==oracle.best && fast.cost==oracle.best,
                "disagreement at "+std::to_string(i)+","+std::to_string(j));
        require((fast.cost==0)==(i==j),"identity failure");
        solutions+=oracle.count;++pairs;
        if(binary(a)&&binary(b)) ++binaryPairs;
        auto half=interpolate(a,b,fast,0.5);
        std::vector<I> w;
        for(double z:half.length){
            require(std::abs(z*k-std::llround(z*k))<1e-6,"nonintegral midpoint");
            w.push_back(std::llround(z*k));
        }
        Tree middle(half.par,w);
        require(reference(enlarged[i],middle).cost==fast.cost*k/2 &&
                reference(middle,enlarged[j]).cost==fast.cost*k/2,"geodesic midpoint failure");
        ++midpoints;
    }
    require(pairs==71824 && solutions==25202272 && binaryPairs==28900,"incomplete enumeration");
    std::cout<<"Trees: "<<trees.size()<<"\nOrdered pairs: "<<pairs<<"\nBinary pairs: "<<binaryPairs
             <<"\nLegal mappings (including empty): "<<solutions
             <<"\nReference and batched costs vs. definition: PASS\nBoth certificates: PASS\n"
             <<"Batched midpoints checked against reference: "<<midpoints<<"\nInvalid inputs rejected: 7\n";
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
