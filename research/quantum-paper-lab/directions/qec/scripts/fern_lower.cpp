// Complete independent trees for Fern and Whaley, pp. 6-7.
// Reuse the tested I,X,Y,Z stabilizer contraction and entropy accumulator.
#define main fern_entropy_cli
#include "fern_entropy.cpp"
#undef main

struct Product {
    double odds=1, actual=1, other=1;
    void append(const Product& z) {
        odds*=z.odds;
        actual*=z.actual;
        other*=z.other;
    }
    Row posterior(double u) const {
        double sign=u<(1-actual)*.5 ? -1 : 1;
        double a=.5/(1+odds), b=a*odds;
        return {a*(1+sign*actual),a*(1-sign*actual),
                b*(1-sign*other),b*(1+sign*other)};
    }
};

struct Choice { uint64_t cut; int alternative; Product value; };
struct Cascade {
    std::array<Choice,1024> table;
    std::mt19937_64 gen;
    void read() {
        for (auto& c:table) {
            auto& v=c.value;
            if (!(std::cin>>c.cut>>c.alternative>>v.odds>>v.actual>>v.other)
                || c.cut>(1ULL<<54) || c.alternative<0 || c.alternative>=1024
                || !(v.odds>0 && std::abs(v.actual)<=1 && std::abs(v.other)<=1))
                throw std::runtime_error("invalid alias entry");
        }
    }
    template<int Groups> Row leaf() {
        Product z;
        for (int i=0;i<Groups;++i) {
            uint64_t r=gen();
            auto& c=table[r>>54];
            z.append((r & ((1ULL<<54)-1))<c.cut ? c.value : table[c.alternative].value);
        }
        return z.posterior((gen()>>11)*0x1.0p-53);
    }
    template<int Depth,int Groups> Row sample() {
        if constexpr (Depth==0) return leaf<Groups>();
        else {
            Block b;
            for (auto& r:b) r=sample<Depth-1,Groups>();
            return combine(b);
        }
    }
};

int main(int argc,char** argv) {
    std::cout<<std::setprecision(17);
    if (argc==2 && std::string(argv[1])=="--posterior") {
        Product z;
        double u;
        while (std::cin>>u>>z.odds>>z.actual>>z.other) {
            for (double x:z.posterior(u)) std::cout<<x<<" ";
            std::cout<<"\n";
        }
        return 0;
    }
    if (argc!=4) return 2;
    Cascade c;
    c.read();
    c.gen.seed(std::stoull(argv[1]));
    int col=std::stoi(argv[2]), n=std::stoi(argv[3]);
    if (col<0 || col>2 || n<1) return 2;
    Moments m;
    for (int j=0;j<n;++j) {
        if (col==0) m.add(c.sample<10,8>());
        if (col==1) m.add(c.sample<9,12>());
        if (col==2) m.add(c.sample<8,12>());
    }
    std::cout<<m.count<<" "<<m.sum<<" "<<m.square<<"\n";
}
