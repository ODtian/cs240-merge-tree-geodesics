#pragma once
#include "tree.hpp"

namespace mt {
// A tree at a given parameter. Node IDs of the two inputs are distinct;
// internal path nodes with equal relative position must be joined.
struct Frame {
    std::vector<int> par{-1};
    std::vector<double> length{0};
    int add(int p,double w) {
        require(p>=0 && p<int(par.size()) && w>0,"invalid interpolated edge");
        par.push_back(p);length.push_back(w);return int(par.size())-1;
    }
    void save(const std::string& filename) const {
        std::ofstream f(filename);
        f<<"node,parent,edge_length\n"<<std::setprecision(17);
        for(std::size_t x=0;x<par.size();++x) f<<x<<','<<par[x]<<','<<length[x]<<'\n';
        f.close(); require(bool(f),"cannot save "+filename);
    }
};

inline Frame interpolate(const Tree& a,const Tree& b,const Answer& sol,double t){
    require(t>=0 && t<=1,"interpolation parameter must be in [0,1]");
    Frame out;
    if(t==0 || t==1){
        const auto& src=t==0?a:b;
        for(int x=1;x<src.n;++x) out.add(src.par[x],double(src.len[x]));
        return out;
    }
    std::vector<int> left(a.n,-1),right(b.n,-1);
    left[0]=right[0]=0;
    for(auto [p,x,q,y]:sol.paths){
        auto l=a.edges(p,x),r=b.edges(q,y);
        I h=a.d[x]-a.d[p], k=b.d[y]-b.d[q];
        // Common denominator h*k is at most 10^18. Compare exact
        // numerators and round only the final output lengths.
        double scale=((1-t)*h+t*k)/double(h*k);
        I last=0;
        std::size_t i=0,j=0;
        int parent=left[p];
        require(parent==right[q] && parent>=0,"invalid certificate order");
        while(i<l.size() && j<r.size()){
            I s=(a.d[l[i]]-a.d[p])*k, z=(b.d[r[j]]-b.d[q])*h;
            I pos=std::min(s,z);
            parent=out.add(parent,double(pos-last)*scale);
            if(s==pos) left[l[i++]]=parent;
            if(z==pos) right[r[j++]]=parent;
            last=pos;
        }
        require(last==h*k && i==l.size() && j==r.size(),"incomplete path merge");
    }
    auto attach=[&](const Tree& src,std::vector<int>& id,double alpha){
        for(int i=1;i<src.n;++i) if(id[i]<0)
            id[i]=out.add(id[src.par[i]],alpha*src.len[i]);
    };
    attach(a,left,1-t); attach(b,right,t);
    return out;
}
} // namespace mt
