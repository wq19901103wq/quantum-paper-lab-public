// Finite 5-in-84 cascade. Different child slots always use disjoint leaves.
#define main fern_entropy_main
#include "fern_entropy.cpp"
#undef main
#include <vector>

using Pool=std::vector<Row>;
struct Alias {
    uint64_t cut;
    double primary, alternate;
    double draw(uint64_t u) const { return u<cut ? primary : alternate; }
};
struct Sampler {
    std::mt19937_64 rng;
    std::array<Alias,4096> x;
    std::array<Alias,128> z;
    static constexpr int widths[]={8,24,72,144,288,576,1152,2304,4608,9216};
    std::array<Pool,10> buffers;
    explicit Sampler(uint64_t seed):rng(seed) {
        for (int k=0;k<9;++k) buffers[k].resize(5*widths[k]);
        for (auto& t:x) std::cin>>t.cut>>t.primary>>t.alternate;
        for (auto& t:z) std::cin>>t.cut>>t.primary>>t.alternate;
        if (!std::cin) throw std::runtime_error("invalid alias tables");
    }
    Row leaf() {
        auto u=rng(), v=rng();
        double b=x[u>>52].draw(u&((1ULL<<52)-1));
        double c=z[v>>57].draw(v&((1ULL<<57)-1));
        if ((rng()>>11)*0x1p-53 < (1-b)*.5) b=-b;
        return {c*(1+b),c*(1-b),(.5-c)*(1-b),(.5-c)*(1+b)};
    }
    void fill(int d, Row* out) {
        if (!d) {
            for (int i=0;i<widths[0];++i) out[i]=leaf();
            return;
        }
        const int n=widths[d-1];
        auto child=buffers[d-1].data();
        for (int j=0;j<5;++j) fill(d-1,child+j*n);
        for (int r=0;r<widths[d];r+=n) {
            int pos[5];
            for (int& i:pos) i=std::uniform_int_distribution<int>(0,n-1)(rng);
            for (int i=0;i<n;++i) {
                Block b;
                for (int j=0;j<5;++j) {
                    b[j]=child[j*n+pos[j]];
                    if (++pos[j]==n) pos[j]=0;
                }
                out[r+i]=combine(b);
            }
        }
    }
};
int main(int argc,char** argv) {
    if (argc!=3) return 2;
    int d=std::stoi(argv[2]);
    if (d<0 || d>9) return 2;
    Sampler s(std::stoull(argv[1]));
    Pool root(s.widths[d]);
    s.fill(d,root.data());
    Moments m;
    for (const auto& r:root) m.add(r);
    std::cout<<std::setprecision(17)<<m.count<<" "<<m.sum<<" "<<m.square<<"\n";
}
