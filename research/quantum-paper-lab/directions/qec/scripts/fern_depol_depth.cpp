// Compiled after Cascade and before the old command-line entry point.
#include <vector>
struct Depol : Cascade {
    static constexpr int width[]={1,2,4,12,36,108,324,972,2916,8748,26244};
    std::array<std::vector<Row>,10> pools;
    Depol(uint64_t seed) {
        gen.seed(seed);
        for (int k=0;k<10;++k) pools[k].resize(5*width[k]);
        read();
    }
    Row redraw(const Row& x) {
        const double u=(gen()>>11)*0x1p-53;
        const int j=u<x[0]?0:u<x[0]+x[1]?1:u<x[0]+x[1]+x[2]?2:3;
        return {x[j], x[j^1], x[j^2], x[j^3]};
    }
    void fill(int depth,Row* out) {
        if (!depth) {
            out[0]=leaf<8>();
            return;
        }
        const int n=width[depth-1];
        auto child=pools[depth-1].data();
        for (int j=0;j<5;++j) fill(depth-1,child+j*n);
        for (int offset=0;offset<width[depth];offset+=n) {
            int pos[5]{};
            if (n>1) for (int& k:pos) k=std::uniform_int_distribution<int>(0,n-1)(gen);
            for (int i=0;i<n;++i) {
                Block block;
                for (int j=0;j<5;++j) {
                    block[j]=redraw(child[j*n+pos[j]]);
                    if (++pos[j]==n) pos[j]=0;
                }
                out[offset+i]=combine(block);
            }
        }
    }
};
int main(int argc, char** argv) {
    if (argc!=3) return 2;
    const int depth=std::stoi(argv[2]);
    if (depth<0 || depth>10) return 2;
    Depol sample(std::stoull(argv[1]));
    std::vector<Row> pool(Depol::width[depth]);
    sample.fill(depth,pool.data());
    Moments moments;
    for (const auto& row:pool) moments.add(row);
    std::cout<<std::setprecision(17)<<moments.count<<" "<<moments.sum<<" "<<moments.square<<"\n";
}
