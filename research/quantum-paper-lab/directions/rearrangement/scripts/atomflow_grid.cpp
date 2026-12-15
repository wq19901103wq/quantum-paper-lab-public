// The sorter sees only the input lattice and the requested central pattern.
#include "sortLatticeByRow.hpp"
#include <iostream>
#include <stdexcept>

static void read_bits(Array2D &a) {
    for (int r=0; r<a.rows(); ++r) for (int c=0; c<a.cols(); ++c) {
        char b;
        if (!(std::cin >> b) || (b!='0' && b!='1')) throw std::runtime_error("input");
        a(r,c) = b=='1';
    }
}

static void board(Array2D &a) {
    for (int r=0; r<a.rows(); ++r) {
        for (int c=0; c<a.cols(); ++c) std::cout << (a(r,c) ? '1' : '0');
        std::cout << '\n';
    }
}

int main() {
    Array2D start(24,24,false), goal(20,16,false);
    read_bits(start);
    read_bits(goal);
    Array2D replay(start);
    hls::stream<ap_uint<512>> fifo;
    HLSMoveStream stream(fifo);
    bool ok=sortLatticeByRowParallel_HLS(start,2,22,4,20,goal,stream);
    #ifndef LEGACY
    if (stream.overflow) return 2;
#endif
    if (fifo.size()!=5*stream.count) return 2;
    std::cout << "GRID " << ok << " " << stream.count << '\n';
    for (unsigned i=0; i<stream.count; ++i) {
        auto &move=stream[i];
        bool done=move.execute(replay);
        std::cout << done << " " << int(move.flags) << " " << int(move.stepsCount) << '\n';
        for (unsigned j=0; j<move.stepsCount; ++j) {
            auto &s=move.steps[j];
            for (unsigned r=0; r<s.rowSelectionCount; ++r) std::cout << s.rowSelection[r] << " ";
            std::cout << "|";
            for (unsigned c=0; c<s.colSelectionCount; ++c) std::cout << " " << s.colSelection[c];
            std::cout << '\n';
        }
    }
    board(replay);
    board(start);
}
