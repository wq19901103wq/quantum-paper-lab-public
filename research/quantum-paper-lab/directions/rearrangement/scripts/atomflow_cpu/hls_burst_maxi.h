#pragma once
// Only the read interface used by AtomFlow is implemented. Addresses/lengths
// count T words (512 bits in AtomFlow), never bytes. No AXI timing is simulated.
#include "ap_int.h"
#include <cstddef>
#include <deque>
#include <memory>
#include <stdexcept>

namespace hls {
template<class T> class burst_maxi {
    struct Request { std::size_t offset, remaining; };
    struct State { T* data; std::size_t size; std::deque<Request> requests; };
    std::shared_ptr<State> state_;
public:
    template<std::size_t N> burst_maxi(T (&data)[N])
        : state_(new State{data, N, {}}) {}
    void read_request(std::size_t offset, std::size_t length) {
        if (offset > state_->size || length > state_->size - offset)
            throw std::out_of_range("HLS CPU burst exceeds backing array");
        if (length) state_->requests.push_back({offset, length});
    }
    T read() {
        if (state_->requests.empty()) throw std::runtime_error("HLS CPU read without request");
        auto& request = state_->requests.front();
        T result = state_->data[request.offset++];
        if (--request.remaining == 0) state_->requests.pop_front();
        return result;
    }
};
}
