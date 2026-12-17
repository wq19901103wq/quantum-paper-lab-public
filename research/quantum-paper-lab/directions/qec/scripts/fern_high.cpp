// Fern & Whaley Table II. Independent trees sampled at the level-seven root.
// Pauli entries are I,X,Y,Z, so translation of a posterior uses XOR.
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>

using Row = std::array<double,4>;
using Counts = std::array<int,6>;
constexpr int grid=5;
using Vector = std::array<double,grid>;
struct Sample { Row prob; double weight; };
using Nodes = std::array<Sample,grid>;

constexpr int stabilizer(int word,int i) {
    constexpr int g[] = {1,3,3,1,0};
    int v=0;
    for (int j=0;j<4;++j) if (word&(1<<j)) v ^= g[(i+5-j)%5];
    return v;
}

template<int S> inline void add(const std::array<Nodes,5>& children,int g,Row& r) {
    for (int k=0;k<4;++k)
        r[k] += children[0][g].prob[stabilizer(S,0)^k]
              * children[1][g].prob[stabilizer(S,1)^k]
              * children[2][g].prob[stabilizer(S,2)^k]
              * children[3][g].prob[stabilizer(S,3)^k]
              * children[4][g].prob[stabilizer(S,4)^k];
}

template<int... S>
inline Sample combine(const std::array<Nodes,5>& children,int g,std::integer_sequence<int,S...>) {
    Row r{};
    (add<S>(children,g,r), ...);
    double z=r[0]+r[1]+r[2]+r[3];
    if (!(z>0)) throw std::runtime_error("empty posterior");
    for (double& x:r) x/=z;
    double w=1;
    for (const auto& c:children) w*=c[g].weight;
    return {r,w};
}

struct Summary {
    int n=0;
    Vector sum{},weight{},weight2{};
    std::array<Vector,grid> cross{};
    void record(const Nodes& a) {
        Vector y;
        for (int i=0;i<grid;++i) {
            double e=-1;
            for (double x:a[i].prob) if (x>0) e-=x*std::log2(x);
            const double w=a[i].weight;
            y[i]=w*e;
            sum[i]+=y[i];
            weight[i]+=w;
            weight2[i]+=w*w;
            for (int j=0;j<=i;++j) cross[i][j]+=y[i]*y[j];
        }
        ++n;
    }
    void print() const {
        std::cout<<n;
        for (auto& v:{sum,weight,weight2}) for (double x:v) std::cout<<" "<<x;
        for (int i=0;i<grid;++i) for (int j=0;j<=i;++j) std::cout<<" "<<cross[i][j];
        std::cout<<"\n";
    }
};

// Lookup tables for the six joint categories (distance, phase bit).
// All channel probabilities used in Table II have strictly positive branch
// masses. Conditional X biases can be negative or zero.
struct Powers { double ratio,phase,bias; };
struct Engine {
    std::mt19937_64 rng;
    double cdf[6]{};
    Powers tab[grid][6][65];
    Summary stats[4];
    void read() {
        double q[grid][6],b[grid][6];
        for (int g=0;g<grid;++g) for (int j=0;j<6;++j) {
            if (!(std::cin>>q[g][j]>>b[g][j]) || !(q[g][j]>0 && std::abs(b[g][j])<=1))
                throw std::runtime_error("invalid input");
        }
        for (int j=0;j<6;++j) cdf[j]=q[2][j]+(j?cdf[j-1]:0);
        if (std::abs(cdf[5]-1)>1e-12) throw std::runtime_error("invalid CDF");
        for (int g=0;g<grid;++g) for (int j=0;j<6;++j) {
            for (int n=0;n<=64;++n)
                tab[g][j][n]={std::pow(q[g][j]/q[2][j],n),
                              std::pow(q[g][j^1]/q[g][j],n),std::pow(b[g][j],n)};
        }
    }
    double uniform() {return (rng()>>11)*0x1.0p-53;}
    Nodes leaf(const Counts& counts,double u) const {
        Nodes nodes;
        double reference=1;
        int flip=0;
        for (int g:{2,0,1,3,4}) {
            double w=1,odds=1,b0=1,b1=1;
            for (int j=0;j<6;++j) {
                const auto& t=tab[g][j][counts[j]];
                w*=t.ratio;
                odds*=t.phase;
                b0*=t.bias;
                b1*=tab[g][j^1][counts[j]].bias;
            }
            if (g==2) {
                flip=u<(1-b0)*.5;
                reference=1+(flip?-b0:b0);
            }
            if (flip) {b0=-b0;b1=-b1;}
            // Ratio of actual parity probabilities conditional on actual z.
            w*=(1+b0)/reference;
            double a=.5/(1+odds), b=a*odds;
            nodes[g]={{a*(1+b0),a*(1-b0),b*(1-b1),b*(1+b1)},w};
        }
        return nodes;
    }
    Nodes sample(int level) {
        Nodes a;
        if (level==7) {
            Counts counts{};
            for (int k=0;k<64;++k) {
                double u=uniform();
                int idx=(u>=cdf[0])+(u>=cdf[1])+(u>=cdf[2])+(u>=cdf[3])+(u>=cdf[4]);
                ++counts[idx];
            }
            a=leaf(counts,uniform());
        } else {
            std::array<Nodes,5> children;
            for (auto& child:children) child=sample(level-1);
            for (int g=0;g<grid;++g)
                a[g]=combine(children,g,std::make_integer_sequence<int,16>{});
        }
        stats[level-7].record(a);
        return a;
    }
};

int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    Engine engine;
    engine.read();
    if (argc==2 && std::string(argv[1])=="--leaf") {
        Counts c{};
        double u;
        while (std::cin>>u) {
            for (auto& x:c) if (!(std::cin>>x) || x<0 || x>64) return 2;
            for (auto& v:engine.leaf(c,u)) {
                std::cout<<v.weight;
                for (auto x:v.prob) std::cout<<" "<<x;
                std::cout<<"\n";
            }
        }
        return 0;
    }
    if (argc!=3) return 2;
    engine.rng.seed(std::stoull(argv[1]));
    for (int i=0,n=std::stoi(argv[2]);i<n;++i) engine.sample(10);
    for (auto& s:engine.stats) s.print();
}
