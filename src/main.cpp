#include "solvers.hpp"
#include "interpolate.hpp"
#include <chrono>
#include <cmath>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif

using namespace mt;
namespace {
using Clock=std::chrono::steady_clock;
std::size_t peakKiB(){
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS counters{};
    if(GetProcessMemoryInfo(GetCurrentProcess(),&counters,sizeof counters))
        return counters.PeakWorkingSetSize/1024;
#endif
    return 0; // no portable peak working set API
}

Tree synthetic(int leaves,bool comb,int variant){
    require(leaves>0 && leaves<=20000,"bad leaf count");
    std::vector<int> p{-1}; std::vector<I> w{0};
    std::vector<Pair> todo{{0,leaves}};
    while(!todo.empty()){
        auto [q,k]=todo.back(); todo.pop_back();
        int x=int(p.size()); p.push_back(q);
        w.push_back(1+(17*x+5*k+variant*(7*x+3))%31);
        if(k>1){
            int left=comb?1:k/2;
            todo.emplace_back(x,k-left);
            todo.emplace_back(x,left);
        }
    }
    return Tree(p,w);
}
struct Result { Answer out; double ms; Frame frame; };
Result run(const Tree& a,const Tree& b,bool fast,double t){
    auto start=Clock::now();
    Answer ans=fast?batched(a,b):reference(a,b);
    auto f=interpolate(a,b,ans,t);
    auto stop=Clock::now();
    verify(a,b,ans);
    return {std::move(ans),std::chrono::duration<double,std::milli>(stop-start).count(),std::move(f)};
}

struct Case { std::string name; Tree a,b; };
Case loadCase(const std::string& name) {
    if(name.rfind("comb-",0)==0 || name.rfind("balanced-",0)==0){
        int k=std::stoi(name.substr(name.find('-')+1));
        bool comb=name[0]=='c';
        return {name,synthetic(k,comb,0),synthetic(k,comb,1)};
    }
    auto load=[](std::string key){return readTree("data/"+key+".tree");};
    if(name.rfind("flow-",0)==0) return {name,load("flow-000"),load(name)};
    if(name.rfind("terrain-",0)==0) return {name,load("terrain-1"),load(name)};
    throw std::runtime_error("unknown benchmark case");
}
void bench(int repeats){
    require(repeats>0 && repeats<=1000,"invalid repetitions");
    std::cout<<"case,n,m,A1,A2,rep,first,distance,ref_cells,new_cells,ref_ms,new_ms\n";
    for(std::string tag:{"balanced-16","balanced-32","balanced-64","balanced-128",
                         "balanced-256","balanced-512","comb-16","comb-32",
                         "comb-48","comb-64","comb-80","comb-96",
                         "flow-001","flow-019","flow-038","flow-075",
                         "flow-150","flow-225","flow-300","terrain-2","terrain-4","terrain-8"}){
        auto test=loadCase(tag);
        const auto& a=test.a;const auto& b=test.b;
        for(int i=0;i<=repeats;++i){
            bool fastFirst=i%2==0;
            auto first=run(a,b,fastFirst,0.5);
            auto second=run(a,b,!fastFirst,0.5);
            auto& ref=fastFirst?second:first;
            auto& opt=fastFirst?first:second;
            require(ref.out.cost==opt.out.cost,"disagreement on "+tag);
            if(i) std::cout<<tag<<','<<a.n<<','<<b.n<<','<<a.ancestors<<','<<b.ancestors
                 <<','<<i<<','<<(fastFirst?"new":"ref")<<','<<ref.out.cost<<','
                 <<ref.out.cells<<','<<opt.out.cells<<','<<std::fixed<<std::setprecision(6)
                 <<ref.ms<<','<<opt.ms<<'\n';
        }
        std::cout.flush();
    }
}
void show(const Tree& a,const Tree& b,const std::string& mode,double t,const std::string& file){
    require(mode=="fast"||mode=="ref"||mode=="both","use fast, ref or both");
    std::cout<<"Input: "<<a.n<<" and "<<b.n<<" nodes; ancestor pairs: "
             <<a.ancestors<<" and "<<b.ancestors<<"\n";
    auto summary=[](const Result& r,bool fast){
        std::cout<<(fast?"Batched":"Reference")<<": distance="<<r.out.cost
                 <<", scalar cells="<<r.out.cells<<", time_ms="<<std::fixed<<std::setprecision(5)
                 <<r.ms<<", certificate=OK\n";
    };
    auto result=run(a,b,mode!="ref",t);
    summary(result,mode!="ref");
    if(mode=="both"){
        auto slow=run(a,b,false,t);
        summary(slow,false);
        require(result.out.cost==slow.out.cost,"distance mismatch");
        std::cout<<"Distances agree. Tied optimal path sets need not be identical.\n";
    }
    std::cout<<"Optimal paths (start -> end, length):\n";
    for(auto [p,x,q,y]:result.out.paths)
        std::cout<<"  "<<p<<" -> "<<x<<" ("<<a.d[x]-a.d[p]<<")  <->  "
                 <<q<<" -> "<<y<<" ("<<b.d[y]-b.d[q]<<")\n";
    std::cout<<"Frame t="<<t<<", nodes="<<result.frame.par.size()<<"\n";
    if(!file.empty()){result.frame.save(file);std::cout<<"Frame: "<<file<<"\n";}
}
}
int main(int argc,char** argv) try {
    std::string arg=argc>1?argv[1]:"demo";
    if(arg=="bench" && argc<=3) {
        bench(argc==3?std::stoi(argv[2]):7);
    } else if(arg=="profile" && argc==4){
        auto tc=loadCase(argv[2]);
        std::string mode=argv[3];
        require(mode=="fast"||mode=="ref","profile one algorithm at a time");
        auto r=run(tc.a,tc.b,mode=="fast",0.5);
        auto peak=peakKiB();
        std::cout<<tc.name<<','<<mode<<','<<r.out.cost<<','<<peak<<'\n';
    } else if(arg=="solve" && argc>=4 && argc<=7){
        auto a=readTree(argv[2]),b=readTree(argv[3]);
        show(a,b,argc>=5?argv[4]:"fast",argc>=6?std::stod(argv[5]):0.5,argc>=7?argv[6]:"");
    } else if(arg=="demo"){
        // No external files or dependencies required.
        Tree a({-1,0,1,1,3,3},{0,2,1,3,6,3}), b({-1,0,1,1},{0,6,7,2});
        show(a,b,"both",0.5,argc>2?argv[2]:"");
        if(argc==1){
            std::cout<<"Run with --help for more commands.\n";
#ifdef _WIN32
            DWORD ids[2]; if(GetConsoleProcessList(ids,2)==1){
                std::cout<<"Press Enter to exit.";std::cin.get();
            }
#endif
        }
    } else {
        std::cout<<"mt demo [frame.csv]\nmt solve left.tree right.tree [fast|ref|both] [t] [frame.csv]\n"
                 <<"mt bench [repetitions]   (run in project root)\n"
                 <<"mt profile CASE fast|ref  (Windows peak working set in KiB; 0 if unavailable)\n";
        return (arg=="--help"||arg=="-h")?0:1;
    }
    return 0;
} catch(const std::exception& e){std::cerr<<"Error: "<<e.what()<<'\n';return 1;}
