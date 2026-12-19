// Exact joint success counts, BDSW quant-ph/9604024v2 Sec. 6.3.
#include <algorithm>
#include <array>
#include <cstdint>
#include <deque>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <utility>
#include <unordered_map>
#include <vector>

using namespace std;
using Rows = array<int,4>;
using Count = __int128_t;
using Hist = array<Count,12>; // indexed by BXOR count
constexpr int gates = 31; // 20 directed BXORs, five Ry, five XRx, pooled Z
int weight(int g) { return g < 20 ? 1 : (g < 30 ? 4 : 20); }

// Rows are phase, amplitude in order, low bit first. Right multiply by G.
int pull(int x, int g) {
    int i = 2 * (g < 20 ? g / 4 : g % 5);
    if (g < 20) {
        int j = 2*(g%4);
        if (j >= i) j += 2;
        return x ^ (((x>>i)&1)<<j) ^ (((x>>(j+1))&1)<<(i+1));
    }
    if (g < 25) return x ^ ((((x>>i)^(x>>(i+1)))&1)*3<<i);
    if (g < 30) return x ^ (((x>>(i+1))&1)<<i);
    return x;
}

uint64_t reduce_rows(Rows& r) {
    // Reduced echelon form with highest bit as pivot.
    uint64_t code = 0;
    for (int i=0; i<4; ++i) {
        swap(r[i], *max_element(r.begin()+i, r.end()));
        if (!r[i]) throw logic_error("rank");
        int pivot = 1 << (31-__builtin_clz(r[i]));
        for (int j=0; j<4; ++j)
            if (j!=i && (r[j]&pivot)) r[j] ^= r[i];
    }
    for (int x:r) code = (code<<10) | x;
    return code;
}

// Eq. (74): undetected weight <= 2 must affect discarded phases only.
// Symplecticity identifies the harmless differences as J times the row span.
bool success(const Rows& r, const vector<int>& errors) {
    for (int x:errors) {
        int p=0;
        for (int a:r) p |= __builtin_parity(a&x);
        if (p) continue;
        int y=((x&341)<<1)|((x&682)>>1);
        for (int a:r) y=min(y,y^a);
        if (y) return false;
    }
    return true;
}

using State = array<int,3>; // up to three simultaneous success checks
vector<array<int,gates>> edges;
vector<int> distance_to_good;
void build_graph() {
    vector<int> errors;
    for (int x=1; x<1024; ++x)
        if (__builtin_popcount((x|(x>>1))&341)<=2) errors.push_back(x);
    unordered_map<uint64_t,int> index;
    vector<Rows> spaces;
    auto add = [&](Rows r) {
        auto code=reduce_rows(r);
        auto res=index.emplace(code, spaces.size());
        if (res.second) spaces.push_back(r);
        return res.first->second;
    };
    add({8,32,128,512});
    edges.reserve(782595);
    deque<int> q;
    for (size_t i=0; i<spaces.size(); ++i) {
        if (success(spaces[i],errors)) q.push_back(i);
        edges.push_back({});
        for (int g=0;g<gates;++g) {
            Rows r=spaces[i];
            for (int& a:r) a=pull(a,g);
            edges[i][g]=add(r);
        }
    }
    if (spaces.size()!=782595 || q.empty()) throw logic_error("space coverage");
    // Every linear gate is its own inverse. Verify this even after quotienting.
    for (size_t i=0;i<edges.size();++i)
        for (int g=0;g<gates;++g)
            if (edges[edges[i][g]][g]!=int(i)) throw logic_error("edge");
    cout<<spaces.size()<<" "<<q.size();
    for (int mode=0;mode<2;++mode) {
        auto todo=q;
        vector<int> dist(edges.size(),100);
        for (int i:todo) dist[i]=0;
        while (!todo.empty()) {
            int i=todo.front(); todo.pop_front();
            for (int g=0;g<gates;++g) {
                int j=edges[i][g], cost=(!mode || g<20);
                if (dist[j]<=dist[i]+cost) continue;
                dist[j]=dist[i]+cost;
                if (cost) todo.push_back(j); else todo.push_front(j);
            }
        }
        cout<<" "<<dist[0];
        if (!mode) distance_to_good=dist;
        if (dist[0] != (mode ? 6 : 9))
            throw logic_error("unexpected minimum");
    }
    cout<<endl;
}

void accumulate_paths(Hist& h, const Hist& prefix, int steps, int g, int sign=1) {
    for (int b=0; b<=steps; ++b)
        h[b+(g<20)]+=sign*weight(g)*prefix[b];
}

// Propagate all constraints through the SAME prefix, from its last gate back.
map<State,Hist> cache[12];
Hist joint(int steps, State state) {
    for (int i:state) if (distance_to_good[i]>steps) return {};
    if (!steps) return {1};
    sort(state.begin(), state.end());
    if (state[0]==state[1]) state[1]=state[2]; // canonicalize multiplicities
    auto [it,fresh]=cache[steps].try_emplace(state,Hist{});
    if (fresh) for (int g=0;g<gates;++g) {
        State next=state;
        for (int& i:next) i=edges[i][g];
        accumulate_paths(it->second,joint(steps-1,next),steps-1,g);
    }
    return it->second;
}

void number(Count x) {
    if (x<0) throw logic_error("negative count");
    if (x>=10) number(x/10);
    cout<<int(x%10);
}

void count_paths(int start) {
    for (int t=start; t<=start+2; ++t) {
        Hist end=joint(t,{0,0,0}), first=end;
        // Remove success at t-1, and at t-2, adding the triple back once.
        if (t>start) for (int g=0;g<gates;++g) {
            int last=edges[0][g];
            accumulate_paths(first,joint(t-1,{0,0,last}),t-1,g,-1);
            if (t==start+2) {
                Hist overlap{};
                for (int h=0;h<gates;++h) {
                    int both=edges[last][h], middle=edges[0][h];
                    accumulate_paths(overlap,joint(start,{0,0,both}),start,h);
                    accumulate_paths(overlap,joint(start,{0,middle,both}),start,h,-1);
                }
                accumulate_paths(first,overlap,t-1,g,-1);
            }
        }
        for (int b=0;b<=t;++b) if (end[b] || first[b]) {
            cout<<t<<" "<<b<<" "; number(end[b]); cout<<" "; number(first[b]); cout<<endl;
        }
    }
}

int main(int argc, char** argv) {
    build_graph();
    // Test mode: count three extra gates after a given unsuccessful prefix.
    if (argc>1) {
        vector<int> restricted(edges.size());
        for (int i=0;i<int(edges.size());++i) {
            int j=i;
            for (int k=argc-1;k>=1;--k) j=edges[j].at(stoi(argv[k]));
            restricted[i]=distance_to_good[j]!=0;
        }
        if (!restricted[0]) throw logic_error("prefix already succeeds");
        distance_to_good.swap(restricted);
    }
    count_paths(argc>1 ? 1 : 9);
}
