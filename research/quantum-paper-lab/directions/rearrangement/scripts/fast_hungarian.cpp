// Integer rectangular Hungarian matching. Targets are rows, occupied sites are
// columns. Only inspect local edges, then certify optimality for omitted edges.
#include <algorithm>
#include <cstdint>
#include <functional>
#include <queue>
#include <utility>
#include <vector>

using Edge = std::pair<int,int>;
using Heap = std::priority_queue<Edge, std::vector<Edge>, std::greater<Edge>>;

extern "C" int assign_grid(int n, int m, int radius, const uint8_t *occupied,
                           int *out, int *u, int *v) {
    const int nr=n*n, nc=m*m, inf=1000000000;
    const int cutoff=radius*radius, a=63, b=50;
    if (n%2!=1 || m%2!=1 || n>101 || m>127 || radius>12800) return -1;
    std::fill(out,out+nr,-1);
    std::fill(u,u+nr,0);
    std::fill(v,v+nc,0);
    std::vector<int> mate(nc,-1), dist(nc,inf), parent(nc), touched, closed;
    std::vector<char> done(nc);
    for (int first=0;first<nr;++first) {
        touched.clear();
        closed.clear();
        Heap queue;
        int i=first, d=0, last=-1;
        while (true) {
            int x=(i%n-n/2)*a+(m/2)*b, y=(i/n-n/2)*a+(m/2)*b;
            int lo=std::max(0,(x-radius+b-1)/b), hi=std::min(m-1,(x+radius)/b);
            for (int r=std::max(0,(y-radius+b-1)/b); r<=std::min(m-1,(y+radius)/b); ++r)
                for (int c=lo;c<=hi;++c) {
                    int j=r*m+c;
                    if (!occupied[j] || done[j]) continue;
                    int cost=(x-c*b)*(x-c*b)+(y-r*b)*(y-r*b);
                    if (cost>cutoff) continue;
                    int nd=d+cost-u[i]-v[j];
                    if (nd<dist[j]) {
                        if (dist[j]==inf) touched.push_back(j);
                        parent[j]=i;
                        dist[j]=nd;
                        queue.emplace(nd,j);
                    }
                }
            while (!queue.empty() && done[queue.top().second]) queue.pop();
            if (queue.empty()) return 1;
            d=queue.top().first;
            last=queue.top().second;
            queue.pop();
            if (mate[last]<0) break;
            done[last]=true;
            closed.push_back(last);
            i=mate[last];
        }
        u[first]+=d;
        for (int j:closed) {
            u[mate[j]]+=d-dist[j];
            v[j]-=d-dist[j];
            done[j]=false;
        }
        while (last>=0) {
            int row=parent[last];
            mate[last]=row;
            std::swap(last,out[row]);
        }
        for (int j:touched) dist[j]=inf;
    }
    // A negative column potential cannot raise the price of an omitted edge.
    if (*std::max_element(u,u+nr)>cutoff) return 2;
    for (int i=0;i<nr;++i) {
        int x=(i%n-n/2)*a+(m/2)*b, y=(i/n-n/2)*a+(m/2)*b;
        for (int r=std::max(0,(y-radius+b-1)/b);r<=std::min(m-1,(y+radius)/b);++r)
            for (int c=std::max(0,(x-radius+b-1)/b);c<=std::min(m-1,(x+radius)/b);++c) {
                int j=r*m+c;
                if (occupied[j] && u[i]+v[j]>(x-c*b)*(x-c*b)+(y-r*b)*(y-r*b)) return -2;
            }
    }
    return 0;
}
