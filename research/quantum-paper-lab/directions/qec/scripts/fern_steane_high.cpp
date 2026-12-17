// Randomized product quadrature for independent Steane subtrees.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using Word = unsigned long long;
using Point = std::array<Word,7>;
struct Atom { double bias, mass; };
using Law = std::vector<Atom>;

// First seven Sobol dimensions. Each column permutes the dyadic strata.
std::vector<Point> net(int n) {
    constexpr int degree[] = {0,1,2,3,3,4,4};
    constexpr int poly[] = {0,0,1,1,2,1,4};
    constexpr int initial[][4] = {{},{1},{1,3},{1,3,1},{1,1,1},{1,1,3,3},{1,3,5,13}};
    Point v[32]{};
    for (int j=0;j<7;j++) {
        int s=degree[j];
        for (int k=0;k<32;k++) {
            Word &x=v[k][j];
            if (!j) x=1ULL<<(63-k);
            else if (k<s) x=Word(initial[j][k])<<(63-k);
            else {
                x=v[k-s][j]^(v[k-s][j]>>s);
                for (int r=1;r<s;r++)
                    if ((poly[j]>>(s-1-r))&1) x^=v[k-r][j];
            }
        }
    }
    std::vector<Point> p(n);
    for (int i=1;i<n;i++)
        for (int j=0;j<7;j++) p[i][j]=p[i-1][j]^v[__builtin_ctz(i)][j];
    return p;
}

// Same Walsh characters as fern_steane_bits.cpp. Stop before the parity
// butterfly: the two halves give row mass and signed parity mass times 8.
inline void lift(const std::array<double,7>& b, Law &out, double &h, int n) {
    auto [a,d,e,f,g,k,j]=b;
    double t[16]={1,a*e*g*j,d*e*k*j,a*d*g*k,f*g*k*j,a*e*f*k,d*e*f*g,a*d*f*j,
                  a*d*e*f*g*k*j,d*f*k,a*f*g,e*f*j,a*d*e,d*g*j,a*k*j,e*g*k};
    for (int r=1;r<=4;r*=2)
        for (int i=0;i<16;i+=2*r)
            for (int l=i;l<i+r;l++) {
                double x=t[l], y=t[l+r];
                t[l]=x+y;
                t[l+r]=x-y;
            }
    for (int i=0;i<8;i++) {
        double w=t[i], z=std::abs(t[i+8]);
        if (!(z<=w+1e-12)) std::abort();
        if (w<=0) continue;
        double bias=std::min(1.,z/w), mass=w/(8*(n ? n : 1));
        if (n) out.push_back({bias,mass});
        else {
            double q=(1-bias)*0.5;
            if (q>0) h-=w*(q*std::log2(q)+(1-q)*std::log2(1-q))/8;
        }
    }
}

struct Batch {
    const Law &base;
    const std::vector<Point> &points;
    std::mt19937_64 rng;
    double entropy=0;

    Law node(int level, int bits, bool top) {
        int n=1<<bits;
        std::vector<std::array<double,7>> rows(n);
        for (int j=0;j<7;j++) {
            // Never feed the same random child law into two sibling slots.
            Law child;
            if (level>3) child=node(level-1,bits-1,false);
            const Law &law=level==3 ? base : child;
            Word shift=rng();
            int at=0;
            double cdf=law[0].mass;
            // Points have zero trailing bits before the shift: a single
            // fractional offset per column suffices for the sorted CDF scan.
            double offset=double((shift<<bits)>>11)*0x1p-53;
            std::vector<double> quantile(n);
            for (int i=0;i<n;i++) {
                double u=(i+offset)/n;
                while (u>=cdf && at+1<int(law.size())) cdf+=law[++at].mass;
                quantile[i]=law[at].bias;
            }
            for (int i=0;i<n;i++)
                rows[i][j]=quantile[(points[i][j]^shift)>>(64-bits)];
        }
        Law out;
        if (!top) out.reserve(8*n);
        for (auto &row:rows) lift(row,out,entropy,top ? 0 : n);
        if (top) entropy/=n;
        else {
            std::sort(out.begin(),out.end(),[](Atom a,Atom b){return a.bias<b.bias;});
            double total=0;
            for (auto a:out) total+=a.mass;
            if (std::abs(total-1)>1e-9) std::abort();
        }
        return out;
    }
};

int main() {
    int level,bits,count;
    Word seed;
    if (std::scanf("%d%d%d%llu",&level,&bits,&count,&seed)!=4 ||
        level<3 || level>7 || bits<level-2 || bits>22 || count<1) return 1;
    Law base;
    double w,q,total=0;
    while (std::scanf("%lf%lf",&w,&q)==2) {
        if (!(w>0 && q>=0 && q<=0.5)) return 2;
        base.push_back({1-2*q,w});
        total+=w;
    }
    if (!(std::abs(total-1)<1e-12)) return 3;
    std::sort(base.begin(),base.end(),[](Atom a,Atom b){return a.bias<b.bias;});
    auto p=net(1<<bits);
    for (int i=0;i<count;i++) {
        Batch batch{base,p,std::mt19937_64(seed+i)};
        batch.node(level,bits,true);
        std::printf("%.17g\n",batch.entropy);
    }
}
