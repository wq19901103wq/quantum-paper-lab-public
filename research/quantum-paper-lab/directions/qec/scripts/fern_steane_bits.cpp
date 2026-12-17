// Exact orbit sum for a mixture of seven independent binary channels.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

using Seven = std::array<int, 7>;
struct Orbit { Seven slots; int size; };
std::vector<Orbit> table[64];
std::vector<double> weight, bias;

void prepare() {
    std::vector<Seven> group;
    for (int a=1; a<=7; ++a)
        for (int b=1; b<=7; ++b)
            for (int c=1; c<=7; ++c)
                if (a!=b && a!=c && b!=c && (a^b)!=c)
                    group.push_back({a,b,a^b,c,a^c,b^c,a^b^c});
    // Six breaks in a sorted multiset encode all possible multiplicities.
    for (int mask=0; mask<64; ++mask) {
        Seven slots{};
        for (int i=1; i<7; ++i)
            slots[i] = slots[i-1] + ((mask>>(i-1))&1);
        do {
            int stabilizer = 0;
            for (const auto &g : group) {
                Seven other;
                for (int i=0; i<7; ++i) other[i] = slots[g[i]-1];
                if (other < slots) { stabilizer=0; break; }
                stabilizer += other==slots;
            }
            if (stabilizer) table[mask].push_back({slots,168/stabilizer});
        } while (std::next_permutation(slots.begin(),slots.end()));
    }
}

inline double xlog(double x) {
    return x>0 ? x*std::log2(x) : 0;
}

double conditional(const double *b, const Seven &s) {
    // Characters (u,v) of syndrome and parity have expectation
    // product of biases on columns i with u.i XOR v = 1.
    double a=b[s[0]], d=b[s[1]], e=b[s[2]], f=b[s[3]],
           g=b[s[4]], h=b[s[5]], j=b[s[6]];
    double t[16] = {1, a*e*g*j, d*e*h*j, a*d*g*h,
                    f*g*h*j, a*e*f*h, d*e*f*g, a*d*f*j,
                    a*d*e*f*g*h*j, d*f*h, a*f*g, e*f*j,
                    a*d*e, d*g*j, a*h*j, e*g*h};
    for (int stride=1; stride<=8; stride*=2)
        for (int i=0; i<16; i+=2*stride)
            for (int k=i; k<i+stride; ++k) {
                double x=t[k], y=t[k+stride];
                t[k]=x+y;
                t[k+stride]=x-y;
            }
    double sum=0;
    for (int i=0; i<8; ++i) {
        double x=t[i], y=t[i+8];
        if (x < -1e-12 || y < -1e-12) std::abort();
        sum += xlog(x+y)-xlog(x)-xlog(y);
    }
    return sum/16;
}

double values[7], mass=0, entropy=0, correction=0;
long long orbits=0, tuples=0;

void visit(int depth, int index, int distinct, int mask, double w) {
    if (depth<7) {
        for (int i=index; i<int(weight.size()); ++i) {
            bool fresh = depth==0 || i!=index;
            if (fresh) values[distinct]=bias[i];
            visit(depth+1,i,distinct+fresh,
                  depth && fresh ? mask|(1<<(depth-1)) : mask,w*weight[i]);
        }
        return;
    }
    double subtotal=0;
    int count=0;
    for (const auto &orbit : table[mask]) {
        subtotal += orbit.size*conditional(values,orbit.slots);
        count += orbit.size;
    }
    orbits += table[mask].size();
    tuples += count;
    mass += w*count;
    double add=w*subtotal-correction;
    double next=entropy+add;
    correction=(next-entropy)-add;
    entropy=next;
}

int main() {
    double w,q;
    while (std::scanf("%lf%lf",&w,&q)==2) {
        weight.push_back(w);
        bias.push_back(1-2*q);
    }
    prepare();
    visit(0,0,0,0,1);
    std::printf("%.17g %.17g %lld %lld\n",entropy,mass,orbits,tuples);
}
