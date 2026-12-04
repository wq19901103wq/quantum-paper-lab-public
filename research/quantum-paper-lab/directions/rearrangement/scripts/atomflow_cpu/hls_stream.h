#pragma once
// Functional CPU FIFO only: unbounded, with no clock or backpressure model.
#include <cstddef>
#include <deque>
#include <stdexcept>

namespace hls {
template<class T> class functional_stream {
    std::deque<T> queue_;
public:
    functional_stream() = default;
    explicit functional_stream(const char*) {}
    void write(const T& value) { queue_.push_back(value); }
    T read() {
        if (queue_.empty()) throw std::runtime_error("read from empty HLS CPU FIFO");
        T value = queue_.front();
        queue_.pop_front();
        return value;
    }
    bool empty() const { return queue_.empty(); }
    std::size_t size() const { return queue_.size(); }
};
// Depth affects synthesized hardware only, not this sequential functional run.
template<class T, int Depth = 0> using stream = functional_stream<T>;
}
