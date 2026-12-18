// Independent trial streams. Bit k stores the XOR of a pair of allowed inputs.
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <map>
#include <utility>
#include <string>

using U = uint64_t;
using Mask = __uint128_t;
using Columns = std::array<Mask, 10>;

Columns initial() {
    Columns x{};
    int bit=0;
    for(int a=0;a<16;++a) for(int b=0;b<a;++b,++bit) {
        auto label=[](int i){return i ? ((i-1)%3+1)<<(2*((i-1)/3)) : 0;};
        int diff=label(a)^label(b);
        for(int j=0;j<10;++j) if((diff>>j)&1) x[j]|=Mask(1)<<bit;
    }
    return x;
}

unsigned next_gate(U& counter) {
    for (;;) {
        U z=(++counter)*UINT64_C(0x9e3779b97f4a7c15);
        z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
        z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);
        z^=z>>31;
        if(z>=16) return z%80;  // 2^64 mod 80 = 16
    }
}

int main(int argc, char** argv) {
    if(argc!=5) return 2;
    U seed=std::stoull(argv[1]), start=std::stoull(argv[2]), n=std::stoull(argv[3]);
    unsigned limit=std::stoul(argv[4]);
    const Columns zero=initial();
    // (length, BXORs) -> count, earliest trial
    std::map<std::pair<unsigned,unsigned>,std::pair<U,U>> counts;
    U steps=0;
    for(U trial=start;trial<start+n;++trial) {
        const U stream=trial+(limit?0:(U(1)<<31));
        U counter=(stream<<32)+seed;
        auto x=zero;
        unsigned cost=0;
        for(unsigned depth=1; ;++depth) {
            unsigned g=next_gate(counter);
            if((counter>>32)!=stream) return 4;
            unsigned i=2*((g%20)/4);
            if(g<20) {
                unsigned j=2*(g%4);
                j+=2*(j>=i);
                x[i]^=x[j];
                x[j+1]^=x[i+1];
                ++cost;
            } else if(g<40) {
                std::swap(x[i],x[i+1]);
            } else if(g>=60) {
                x[i+1]^=x[i];
            }
            const Mask seen=x[3]|x[5]|x[7]|x[9];
            if(!((x[0]|x[1])&~seen)) {
                if(__builtin_popcountll(U(seen))+__builtin_popcountll(U(seen>>64))!=120)
                    return 3;
                auto& hit=counts[{depth,cost}];
                if(!hit.first++) hit.second=trial;
                steps+=depth;
                break;
            }
            if(depth==limit) {steps+=depth;break;}
        }
    }
    std::cout<<seed<<" "<<start<<" "<<n<<" "<<limit<<" "<<steps<<"\n";
    for(const auto& row:counts)
        std::cout<<row.first.first<<" "<<row.first.second<<" "<<row.second.first<<" "<<row.second.second<<"\n";
}
