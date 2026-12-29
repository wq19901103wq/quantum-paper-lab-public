// Sparse CSS implementation of Miao et al., Eqs. 5-10. Compile with C++17.
// Pauli bits: X=1, Z=2, Y=3. Check rows and edge weights in row-major order.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <unordered_map>
using std::vector;

struct Decoder {
    int n,m,L,E;
    double prior;
    vector<int> idx, row, check_sign, dual, diff;
    vector<double> first, msg, sums, out;
    vector<float> weights;
    const float *vn, *cn, *bias;
    // Cache *identical* low-weight patterns, including logical class, never syndrome alone.
    std::unordered_map<uint64_t,int> memo;
    Decoder(int N,int M,int K,int rounds,double ep,const int* h,const int* g,const float* w):
      n(N),m(M),L(rounds),prior(std::log(3*(1-ep)/ep)),check_sign(m),diff(n),sums(2*n) {
        row.push_back(0);
        for(int r=0;r<m;r++){
            for(int v=0;v<n;v++) if(h[r*n+v]) idx.push_back(v+(r>=m/2?n:0));
            row.push_back((int)idx.size());
        }
        for(int r=0;r<K;r++){
            for(int v=0;v<n;v++) if(g[r*n+v]) dual.push_back(2*v+(r>=K/2));
            dual.push_back(-1);
        }
        E=(int)idx.size();
        weights.assign(w,w+E*(2*L+1)+n*(L+1));
        vn=weights.data(); cn=vn+(L+1)*E; bias=cn+L*E;
        first.resize(E); msg.resize(E); out.resize(E);
        for(int j=0;j<E;j++)
            out[j]=std::tanh((std::log1p(std::exp(prior*bias[idx[j]%n]))-std::log(2.))*vn[j]*.5);
        for(int r=0;r<m;r++) check(r,0,1,first.data());
    }
    void check(int r,int t,int sign,double *dst) {
        int a=row[r], b=row[r+1];
        double product=sign;
        for(int j=a;j<b;j++) product*=out[j];
        for(int j=a;j<b;j++){
            double p;
            if(out[j]!=0.0) p=product/out[j];
            else {
                p=sign;
                for(int k=a;k<b;k++) if(k!=j) p*=out[k];
            }
            dst[j]=(std::abs(p)>=1 ? std::copysign(60.,p) : 2*std::atanh(p))*cn[t*E+j];
        }
    }
    // 0 = exact, 1 = nontrivial stabilizer, 2 = unmatched, 3 = logical error.
    int decode(const uint8_t *err){
        uint64_t key=0;
        int wt=0;
        for(int i=0;i<n;i++) if(err[i]){
            if(++wt>3) break;
            key=(key<<10)|(4*i+err[i]);
        }
        if(!wt) return 0;
        if(wt<=3){
            auto it=memo.find(key);
            if(it!=memo.end()) return it->second;
        }
        int result=solve(err);
        if(wt<=3 && memo.size()<600000) memo[key]=result;
        return result;
    }
    int solve(const uint8_t *err){
        for(int r=0;r<m;r++){
            int s=0, shift=r<m/2;
            int offset=shift?0:n;
            for(int j=row[r];j<row[r+1];j++) s^=err[idx[j]-offset];
            check_sign[r]=1-2*((s>>shift)&1);
        }
        for(int t=0;t<L;t++){
            std::fill(sums.begin(),sums.end(),0.);
            for(int r=0;r<m;r++){
                if(!t){
                    for(int j=row[r];j<row[r+1];j++) msg[j]=first[j]*check_sign[r];
                }else check(r,t,check_sign[r],msg.data());
                for(int j=row[r];j<row[r+1];j++) sums[idx[j]]+=msg[j];
            }
            bool exact=true;
            for(int v=0;v<n;v++){
                double b=prior*bias[(t+1)*n+v];
                double x=b+sums[v+n], z=b+sums[v], y=x+sums[v];
                int hat=(x>0 && z>0 && y>0)?0:((x<y && x<z)?1:((z<x && z<y)?2:3));
                diff[v]=hat^err[v];
                exact &= (diff[v]==0);
            }
            if(exact) return 0;
            bool match=true;
            for(int r=0;r<m && match;r++){
                int s=0, shift=r<m/2;
                int offset=shift?0:n;
                for(int j=row[r];j<row[r+1];j++) s^=diff[idx[j]-offset];
                match=!((s>>shift)&1);
            }
            if(match){
                int s=0;
                for(int q:dual){
                    if(q<0){if(s) return 3;}
                    else s^=(diff[q/2]>>(1-q%2))&1;
                }
                return 1;
            }
            if(t+1==L) break;
            for(int v=0;v<n;v++){
                double b=prior*bias[(t+1)*n+v];
                double u=sums[v], w=sums[v+n];
                // softplus(z+b)-softplus(z) = log((exp(-z)+exp(b))/(exp(-z)+1)).
                double eb=std::exp(b);
                auto q=[eb,b](double z){
                    if(z < -700) return 0.;
                    double f=std::exp(-z);
                    return std::log((f+eb)/(f+1));
                };
                sums[v]=u+q(w); sums[v+n]=w+q(u);
            }
            for(int j=0;j<E;j++)
                out[j]=std::tanh(.5*std::clamp(sums[idx[j]]-msg[j],-60.,60.)*vn[(t+1)*E+j]);
        }
        return 2;
    }
};

extern "C" Decoder* init(int n,int m,int k,int L,double ep,const int* h,const int* g,const float* w){
    return new Decoder(n,m,k,L,ep,h,g,w);
}
extern "C" void release(Decoder* d){delete d;}
extern "C" int run(Decoder* d,const uint8_t *data,int size,uint8_t *answers,int goal){
    for(int b=0;b<size;b++){
        answers[b]=d->decode(data+b*d->n);
        if(answers[b]>=2 && !--goal) return b+1;
    }
    return size;
}
