// Independent trees for Fern & Whaley Fig. 1, with the sampled Pauli as reference.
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

struct Moments {
    uint64_t count=0;
    double sum=0, square=0;
    void add(const Row& r) {
        double h=0;
        for (double x:r) if (x>0) h -= x*std::log2(x);
        ++count;
        sum += h;
        square += h*h;
    }
};

struct Entry {
    uint64_t threshold;
    int alias;
    Row row;
};

struct Tree {
    std::array<Entry,2048> table;
    std::mt19937_64 rng;
    std::array<Moments,11> moments{};
    std::array<int,11> seen{};

    Row draw() {
        uint64_t v = rng();
        const auto& item=table[v>>53];
        return ((v & ((1ULL<<53)-1))<item.threshold) ? item.row : table[item.alias].row;
    }

    template<int Level> Row visit() {
        Block children;
        for (auto& c:children) {
            if constexpr (Level==3) c=draw();
            else c=visit<Level-1>();
        }
        Row z=combine(children);
        if (seen[Level]++<25) moments[Level].add(z);
        return z;
    }
};

int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    if (argc==2 && std::string(argv[1])=="--block") {
        Block a;
        for (auto& r:a) for (auto& x:r) if (!(std::cin>>x)) return 2;
        for (auto x:combine(a)) std::cout<<x<<" ";
        std::cout<<"\n";
        return 0;
    }
    if (argc!=3) return 2;
    Tree tree;
    tree.rng.seed(std::stoull(argv[1]));
    const int n=std::stoi(argv[2]);
    for (auto& e:tree.table) {
        if (!(std::cin>>e.threshold>>e.alias) || e.threshold>(1ULL<<53) ||
            e.alias<0 || e.alias>=2048) return 2;
        for (auto& x:e.row) if (!(std::cin>>x) || !(x>=0 && x<=1)) return 2;
    }
    for (int j=0;j<n;++j) {
        tree.seen.fill(0);
        tree.visit<10>();
    }
    for (int i=3;i<=10;++i) {
        auto& s=tree.moments[i];
        std::cout<<i<<" "<<s.count<<" "<<s.sum<<" "<<s.square<<"\n";
    }
}
