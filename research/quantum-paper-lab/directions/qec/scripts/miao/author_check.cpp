// Feed the upstream decoder explicit Pauli strings. Its public API only samples
// random errors, so expose fields in this translation unit for the replay test.
#include <filesystem>
#include <string>
#include <string_view>
#include <vector>
#include <iostream>
#define private public
#include "stabilizerCodes.h"
#undef private

// Unpack our row-major float32 edge weights into the authors' data structure.
// All check updates, decisions, and stabilizer tests run in their code.
static void unpack(fileReader &fr, unsigned rounds) {
    auto value=[](){
        float x;
        if (!std::cin.read(reinterpret_cast<char*>(&x),sizeof(x)))
            throw std::runtime_error("Truncated weights");
        return double(x);
    };
    fr.trained_iter=rounds;
    for(unsigned t=0; t<=rounds; ++t) {
        fr.weights_vn.emplace_back();
        auto &vn=fr.weights_vn.back();
        for(auto d:fr.dv) vn.emplace_back(d);
        for(unsigned i=0;i<fr.M;++i)
            for(unsigned j=0;j<fr.dc[i];++j) vn[fr.Mc[i][j]][fr.Mck[i][j]]=value();
    }
    for(unsigned t=0;t<rounds;++t) {
        fr.weights_cn.emplace_back();
        for(auto d:fr.dc) {
            fr.weights_cn.back().emplace_back(d);
            for(auto &w:fr.weights_cn.back().back()) w=value();
        }
    }
    fr.weights_llr.assign(rounds+1,std::vector<double>(fr.N));
    for(auto &row:fr.weights_llr) for(auto &w:row) w=value();
}

int main(int argc,char **argv) {
    bool frozen=argc==1;
    unsigned n=frozen?128:200, rounds=frozen?18:std::stoul(argv[1]);
    auto type=stabilizerCodesType::toric;
    fileReader reader(n,2,3*n,type,frozen);
    if(!frozen) unpack(reader,rounds);
    stabilizerCodes model(n,2,3*n,type,reader,true);
    std::string s;
    while(std::cin >> s) {
        if (s.size()!=n) return 2;
        model.error.clear();
        model.syn.clear();
        for(char x:s) model.error.push_back(x-'0');
        model.calculate_syndrome();
        auto status=model.flooding_decode(rounds,frozen?.37:.45);
        int answer=!status[0]?2:(!status[1]?3:(model.error==model.error_hat?0:1));
        std::cout << answer << '\n';
    }
}
