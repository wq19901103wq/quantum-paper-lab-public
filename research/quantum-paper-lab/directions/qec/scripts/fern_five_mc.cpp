// Stabilizer contraction from fern_entropy.cpp.
#include <vector>
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>

using Row = std::array<double,4>;  // I X Y Z, Pauli multiplication is XOR
using Block = std::array<Row,5>;

constexpr int factor(int s, int pos) {
    constexpr int gen[] = {1,3,3,1,0};  // XZZXI
    int result = 0;
    for (int j=0;j<4;++j) if ((s>>j)&1) result ^= gen[(pos+5-j)%5];
    return result;
}

template<int S> inline void accumulate(const Block& a, Row& z) {
    for (int k=0;k<4;++k)
        z[k] += a[0][factor(S,0)^k]*a[1][factor(S,1)^k]*a[2][factor(S,2)^k]
              * a[3][factor(S,3)^k]*a[4][factor(S,4)^k];
}

template<int... S> inline Row combine(const Block& a, std::integer_sequence<int,S...>) {
    Row z{};
    (accumulate<S>(a,z), ...);
    double sum = z[0]+z[1]+z[2]+z[3];
    if (!(sum>0)) throw std::runtime_error("zero syndrome mass");
    for (auto& x:z) x /= sum;
    return z;
}

inline Row combine(const Block& a) {
    return combine(a,std::make_integer_sequence<int,16>{});
}


Row channel(bool dep, double p) {
    if (!(p>0 && (dep ? p<1.0/3 : p<=0.5)))
        throw std::invalid_argument("p outside channel range");
    return dep ? Row{1-3*p,p,p,p} : Row{(1-p)*(1-p),p*(1-p),p*p,p*(1-p)};
}

struct Point {
    double p, hit, miss;
    std::array<Row,1024> first;

    Point(bool dep, double p0, double target): p(target) {
        Row prob=channel(dep,p);
        hit=std::log1p((p-p0)/p0);
        double scale=dep ? 3 : 1;
        miss=std::log1p(scale*(p0-p)/(1-scale*p0));
        for (int code=0;code<1024;++code) {
            Block block;
            for (int i=0;i<5;++i) {
                int error=(code>>(2*i))&3;
                for (int k=0;k<4;++k) block[i][k]=prob[error^k];
            }
            first[code]=combine(block);
        }
    }

    double entropy(const std::vector<int>& codes, std::vector<Row>& nodes) const {
        for (size_t i=0;i<codes.size();++i) nodes[i]=first[codes[i]];
        for (size_t n=codes.size();n>1;n/=5) {
            for (size_t i=0;i<n;i+=5)
                nodes[i/5]=combine({nodes[i],nodes[i+1],nodes[i+2],nodes[i+3],nodes[i+4]});
        }
        double h=0;
        for (double x:nodes[0]) if (x>0) h-=x*std::log2(x);
        return h;
    }
};

struct Sums {
    double score=0, weight=0, square=0;
};

int main(int argc, char** argv) try {
    std::cout<<std::setprecision(17);
    if (argc==1) {
        Block block;
        for (auto& r:block) for (double& x:r) if (!(std::cin>>x)) return 2;
        for (double x:combine(block)) std::cout<<x<<" ";
        std::cout<<"\n";
        return 0;
    }
    if (argc<8) throw std::invalid_argument("TABLE LEVEL P0 GROUPS TREES_PER_GROUP SEED P [P ...]");
    bool dep=std::string(argv[1])=="III";
    if (!dep && std::string(argv[1])!="IV") throw std::invalid_argument("unknown table");
    int level=std::stoi(argv[2]), groups=std::stoi(argv[4]), trees=std::stoi(argv[5]);
    if (level<1 || level>7 || groups<1 || trees<1) throw std::invalid_argument("invalid dimensions");
    double p0=std::stod(argv[3]);
    Row prob=channel(dep,p0);
    std::mt19937_64 rng(std::stoull(argv[6]));
    std::vector<Point> grid;
    grid.reserve(argc-7);
    for (int i=7;i<argc;++i) grid.emplace_back(dep,p0,std::stod(argv[i]));
    int n=1;
    for (int i=0;i<level;++i) n*=5;
    int trials=dep ? n : 2*n;
    std::vector<int> codes(n/5);
    std::vector<Row> nodes(n/5);
    std::cout<<"group,p,trees,sum_w_h_minus_1,sum_w,sum_w2\n";
    for (int group=0;group<groups;++group) {
        std::vector<Sums> sums(grid.size());
        for (int t=0;t<trees;++t) {
            int hits=0;
            for (int& code:codes) {
                code=0;
                for (int i=0;i<5;++i) {
                    double u=(rng()>>11)*0x1p-53;
                    int e=(u>=prob[0])+(u>=prob[0]+prob[1])+(u>=prob[0]+prob[1]+prob[2]);
                    code|=e<<(2*i);
                    hits+=(e!=0)+(!dep && e==2);
                }
            }
            // Upper syndromes are determined by the physical draw.
            for (size_t j=0;j<grid.size();++j) {
                const auto& point=grid[j];
                double w=std::exp(hits*point.hit+(trials-hits)*point.miss);
                auto& s=sums[j];
                s.score+=w*(point.entropy(codes,nodes)-1);
                s.weight+=w;
                s.square+=w*w;
                if (!std::isfinite(s.square) || !std::isfinite(s.score) || w*w==0)
                    throw std::range_error("unstable weights or entropy, use a closer grid");
            }
        }
        for (size_t j=0;j<grid.size();++j) {
            const auto& s=sums[j];
            std::cout<<group<<','<<grid[j].p<<','<<trees<<','<<s.score<<','<<s.weight<<','<<s.square<<'\n';
        }
    }
} catch (const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 2;
}
