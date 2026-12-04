// Binary host adapter for the unchanged author reconstruct() function.
// No cycle, DDR bandwidth, or FPGA resource model is supplied here.
#include "image_analysis.hpp"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

template<class T> void read(std::ifstream& f, T* p, std::size_t n) {
    if (!f.read(reinterpret_cast<char*>(p), sizeof(T)*n))
        throw std::runtime_error("truncated host input");
}
template<std::size_t N> void pack(ap_uint<512> (&dest)[N], const float* src, std::size_t n) {
    for (std::size_t i=0; i<n; ++i) {
        uint32_t bits;
        std::memcpy(&bits, src+i, sizeof(bits));
        dest[i/16].range(32*(i%16)+31,32*(i%16)) = bits;
    }
}
int main(int argc, char** argv) {
    try {
        if (argc != 3) throw std::runtime_error("expected input.bin output.bin");
        std::ifstream f(argv[1], std::ios::binary);
        int32_t dims[3]; read(f,dims,3);
        const int n=dims[0], rows=dims[1], cols=dims[2];
        if(n<1 || n>2000 || rows<31 || cols<31 || rows>1024 || cols>1024)
            throw std::runtime_error("unsupported shape");
        atom_location locations[2000] = {};
        for(int i=0; i<n; ++i) {
            float yx[2]; read(f,yx,2);
            if(!std::isfinite(yx[0]) || !std::isfinite(yx[1]) ||
               std::round(yx[0])<15 || std::round(yx[1])<15 ||
               std::round(yx[0])+15>=rows || std::round(yx[1])+15>=cols)
                throw std::runtime_error("window extends past image");
            locations[i].y=yx[0]; locations[i].x=yx[1];
        }
        float projector[31*31]; read(f,projector,31*31);
        float sums[IMAGE_PROJECTION_SIZE] = {}; read(f,sums,1);
        std::vector<float> raw(rows*cols); read(f,raw.data(),raw.size());
        if (f.peek()!=std::ifstream::traits_type::eof()) throw std::runtime_error("extra host input");
        float padded_proj[31*32] = {};
        for(int y=0; y<31; ++y)
            for(int x=0; x<31; ++x) padded_proj[y*32+x]=projector[y*31+x];
        std::vector<float> padded(1024*1024,0);
        for(int y=0; y<rows; ++y)
            for(int x=0; x<cols; ++x) padded[y*1024+x]=raw[y*cols+x];
        static ap_uint<512> image[1024*1024/16];
        static ap_uint<512> projs[31*32/16];
        pack(image,padded.data(),padded.size());
        pack(projs,padded_proj,31*32);
        int sizes[IMAGE_PROJECTION_SIZE] = {31*31};
        float out[2000] = {};
        reconstruct(n,31,31,locations,1,1,projs,sums,sizes,image,rows,cols,out);
        std::ofstream output(argv[2],std::ios::binary);
        output.write(reinterpret_cast<char*>(out),n*sizeof(float));
        if(!output) throw std::runtime_error("cannot write output");
    } catch(const std::exception& e) { std::cerr<<e.what()<<'\n'; return 1; }
}
