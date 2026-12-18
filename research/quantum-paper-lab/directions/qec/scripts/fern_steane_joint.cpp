// Joint IXYZ posteriors in the sampled error frame. Multiplication modulo phase is XOR.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <thread>
#include <utility>
#include <vector>
using Row=std::array<double,4>;
using Block=std::array<Row,7>;

constexpr int generator(int s,int i) {
    return __builtin_parity((s/8)&i) ^ (3*__builtin_parity((s%8)&i));
}
template<int S> inline void add(const Block& r,Row& u) {
    for(int k=0;k<4;k++)
        u[k]+=r[0][generator(S,1)^k]*r[1][generator(S,2)^k]*
              r[2][generator(S,3)^k]*r[3][generator(S,4)^k]*
              r[4][generator(S,5)^k]*r[5][generator(S,6)^k]*r[6][generator(S,7)^k];
}
template<int... S> inline Row combine(const Block& r,std::integer_sequence<int,S...>) {
    Row u{};
    (add<S>(r,u),...);
    double z=u[0]+u[1]+u[2]+u[3];
    if(!(z>0)) throw std::runtime_error("zero block mass");
    for(double& x:u) x/=z;
    return u;
}
static double H(const Row& r) {
    double h=0;
    for(double x:r) if(x>0) h-=x*std::log2(x);
    return h;
}
// Exactly marginalize the seven physical errors to syndrome and logical parity.
// The joint law, not just the syndrome, is required to center each child.
struct First {
    Row row[256]{};
    double mass[256]{};
    explicit First(double p) {
        for(int word=0;word<16384;word++) {
            int index=0;
            double w=1;
            for(int i=1;i<=7;i++) {
                int e=(word>>(2*(i-1)))&3;
                index^=e ^ (e==1||e==2 ? i<<2:0) ^ (e==2||e==3 ? i<<5:0);
                w*=e?p:1-3*p;
            }
            mass[index]+=w;
        }
        double total=0;
        for(int i=0;i<256;i++) {
            double s=0;
            for(int k=0;k<4;k++) s+=mass[i^k];
            for(int k=0;k<4;k++) row[i][k]=mass[i^k]/s;
            total+=mass[i];
        }
        if(std::abs(total-1)>1e-11) throw std::runtime_error("first mass");
    }
};
// For high levels marginalize two levels before sampling. A sector is
// (Fano orbit of the seven inner classes, outer syndrome, actual logical).
struct Orbit { int multiplicity; std::array<int,7> classes; };
struct Second {
    std::vector<Row> row;
    std::vector<double> mass;
    Second(const std::vector<Orbit>& orbits) {
        std::array<double,5> prob;
        std::array<Row,5> post;
        for(int i=0;i<5;i++) {
            std::cin>>prob[i];
            for(double& v:post[i]) std::cin>>v;
        }
        if(!std::cin) throw std::runtime_error("expected first-level classes");
        double total=0, entropy=0;
        for(const auto& o:orbits) {
            double weight=o.multiplicity;
            std::array<double,256> dp{};
            dp[0]=1;
            for(int j=0;j<7;j++) {
                int c=o.classes[j];
                weight*=prob.at(c);
                const Row& p=post.at(c);
                int x=1+4*(j+1),z=3+32*(j+1);
                const auto old=dp;
                for(int i=0;i<256;i++)
                    dp[i]=p[0]*old[i]+p[1]*old[i^x]+p[2]*old[i^x^z]+p[3]*old[i^z];
            }
            for(int i=0;i<256;i++) {
                double s=dp[i]+dp[i^1]+dp[i^2]+dp[i^3];
                Row r;
                for(int k=0;k<4;k++) r[k]=dp[i^k]/s;
                row.push_back(r);
                mass.push_back(weight*dp[i]);
                total+=mass.back();
                entropy+=mass.back()*H(r);
            }
        }
        if(std::abs(total-1)>1e-9) throw std::runtime_error("second mass");
        std::cerr<<std::setprecision(15)<<"second "<<total<<" "<<entropy<<"\n";
    }
};
// Walker alias table padded to a power of two for independent bit fields.
struct Alias {
    std::vector<double> cutoff;
    std::vector<int> other;
    explicit Alias(const std::vector<double>& mass) {
        int n=1;
        while(n<int(mass.size())) n*=2;
        cutoff.resize(n);
        other.resize(n);
        std::vector<int> small,large;
        for(int i=0;i<n;i++){
            cutoff[i]=i<int(mass.size())?mass[i]*n:0;
            (cutoff[i]<1?small:large).push_back(i);
        }
        while(!small.empty()&&!large.empty()) {
            int a=small.back(),b=large.back();
            small.pop_back(); large.pop_back();
            other[a]=b;
            cutoff[b]-=1-cutoff[a];
            (cutoff[b]<1?small:large).push_back(b);
        }
        for(int v:small) cutoff[v]=1;
        for(int v:large) cutoff[v]=1;
        std::vector<double> check(n);
        for(int i=0;i<n;i++) {
            check[i]+=cutoff[i]/n;
            check[other[i]]+=(1-cutoff[i])/n;
        }
        for(int i=0;i<n;i++)
            if(std::abs(check[i]-(i<int(mass.size())?mass[i]:0))>1e-10)
                throw std::runtime_error("alias probability");
    }
    int sample(uint64_t u) const {
        int i=u&(cutoff.size()-1);
        return (u>>20)*0x1p-44<cutoff[i]?i:other[i];
    }
};
struct Sums {double residual=0,w=0,w2=0;};
int main(int ac,char** av) {
    if(ac<8) return 2;
    int G=std::atoi(av[1]), T=std::atoi(av[2]), L=std::atoi(av[3]), threads=std::atoi(av[4]);
    double p0=std::atof(av[5]);
    uint64_t seed=std::strtoull(av[6],nullptr,10);
    if(G<1||T<1||L<1||L>7||threads<1||!(p0>0&&p0<1./3)) return 2;
    First base(p0);
    std::vector<First> laws;
    std::vector<double> ps;
    for(int z=7;z<ac;z++) {
        double p=std::atof(av[z]);
        if(!(p>0&&p<1./3)) return 2;
        ps.push_back(p);
        laws.emplace_back(p);
        for(int i=0;i<256;i++) laws.back().mass[i]/=base.mass[i];
    }
    std::vector<Second> deep;
    if(L>=5) {
        std::vector<Orbit> orbits(930);
        for(auto& o:orbits) {
            std::cin>>o.multiplicity;
            for(int& c:o.classes) std::cin>>c;
        }
        for(size_t z=0;z<ps.size();z++) deep.emplace_back(orbits);
    }
    const bool high=L>=5;
    if(high && ps.at(1)!=p0) throw std::runtime_error("middle grid point must be p0");
    Alias sampler(high?deep[1].mass:std::vector<double>{1.});
    if(high) {
        auto source=deep[1].mass;
        for(auto& law:deep)
            for(size_t i=0;i<source.size();i++) law.mass[i]/=source[i];
    }
    int count=1;
    for(int i=high?2:1;i<L;i++) count*=7;
    std::vector<std::vector<Sums>> sums(G,std::vector<Sums>(ps.size()));
    auto run=[&](int worker){
        std::vector<int> idx(count);
        std::vector<Row> n(count);
        double cdf[256]{}, total=0;
        for(int i=0;i<256;i++) cdf[i]=total+=base.mass[i];
        for(int g=worker;g<G;g+=threads) {
            std::mt19937_64 rng(seed+g);
            for(int t=0;t<T;t++) {
                for(int j=0;j<count;j++) {
                    if(high) {idx[j]=sampler.sample(rng());continue;}
                    double u=(rng()>>11)*0x1p-53*total;
                    idx[j]=int(std::upper_bound(cdf,cdf+255,u)-cdf);
                }
                for(size_t z=0;z<ps.size();z++) {
                    const Row* rows=high?deep[z].row.data():laws[z].row;
                    const double* weights=high?deep[z].mass.data():laws[z].mass;
                    double w=1;
                    for(int j=0;j<count;j++) {
                        n[j]=rows[idx[j]];
                        w*=weights[idx[j]];
                    }
                    for(int len=count;len>1;len/=7) for(int q=0;q<len/7;q++) {
                        Block b;
                        std::copy_n(n.data()+q*7,7,b.begin());
                        n[q]=combine(b,std::make_integer_sequence<int,64>{});
                    }
                    auto& a=sums[g][z];
                    a.residual+=w*(H(n[0])-1);
                    a.w+=w;
                    a.w2+=w*w;
                }
            }
            std::cerr<<"group "<<g<<" finished\n";
        }
    };
    std::vector<std::thread> pool;
    for(int i=0;i<std::min(threads,G);i++) pool.emplace_back(run,i);
    for(auto& t:pool) t.join();
    std::cout<<"group,p,trees,sum_w_h_minus_1,sum_w,sum_w2\n";
    for(int g=0;g<G;g++) for(size_t z=0;z<ps.size();z++){
        const auto& a=sums[g][z];
        std::cout<<g<<','<<std::setprecision(17)<<ps[z]<<','<<T<<','<<a.residual<<','<<a.w<<','<<a.w2<<'\n';
    }
}
