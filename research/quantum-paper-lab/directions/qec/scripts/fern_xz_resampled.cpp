// Independent conditional Pauli references on every use of a child.
// Built with the common definitions preceding main in fern_xz_depth.cpp.

struct Resampled : Sampler {
    using Sampler::Sampler;
    Row refresh(const Row& x) {
        const double u=(rng()>>11)*0x1p-53;
        const int j=(u<x[0]) ? 0 : (u<x[0]+x[1]) ? 1 : (u<x[0]+x[1]+x[2]) ? 2 : 3;
        return {x[j],x[j^1],x[j^2],x[j^3]};
    }
    void fill_fresh(int d, Row* out) {
        if (!d) return fill(0,out);
        const int n=widths[d-1];
        auto child=buffers[d-1].data();
        for (int j=0;j<5;++j) fill_fresh(d-1,child+j*n);
        for (int r=0;r<widths[d];r+=n) {
            int pos[5];
            for (int& i:pos) i=std::uniform_int_distribution<int>(0,n-1)(rng);
            for (int i=0;i<n;++i) {
                Block b;
                for (int j=0;j<5;++j) {
                    b[j]=refresh(child[j*n+pos[j]]);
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
    Resampled s(std::stoull(argv[1]));
    Pool root(s.widths[d]);
    s.fill_fresh(d,root.data());
    Moments m;
    for (const auto& r:root) m.add(r);
    std::cout<<std::setprecision(17)<<m.count<<" "<<m.sum<<" "<<m.square<<"\n";
}
