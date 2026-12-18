// Grouped importance sampling for Fern's five-qubit pure X/Z channel.
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using Row = std::array<double, 4>;
using Block = std::array<Row, 5>;
constexpr int factor(int s, int pos) {
  constexpr int gen[] = {1, 3, 3, 1, 0};
  int x = 0;
  for (int j = 0; j < 4; ++j)
    if ((s >> j) & 1)
      x ^= gen[(pos + 5 - j) % 5];
  return x;
}
template <int S> inline void accumulate(const Block &a, Row &z) {
  for (int k = 0; k < 4; ++k)
    z[k] += a[0][factor(S, 0) ^ k] * a[1][factor(S, 1) ^ k] *
            a[2][factor(S, 2) ^ k] * a[3][factor(S, 3) ^ k] *
            a[4][factor(S, 4) ^ k];
}
template <int... S>
inline Row combine(const Block &a, std::integer_sequence<int, S...>) {
  Row z{};
  (accumulate<S>(a, z), ...);
  double t = z[0] + z[1] + z[2] + z[3];
  if (!(t > 0))
    throw std::runtime_error("zero syndrome mass");
  for (auto &x : z)
    x /= t;
  return z;
}
inline Row combine(const Block &a) {
  return combine(a, std::make_integer_sequence<int, 16>{});
}
double entropy(const Row &r) {
  double h = 0;
  for (double x : r)
    if (x > 0)
      h -= x * std::log2(x);
  return h;
}
struct Point {
  double p, hit, miss;
  std::array<Row, 1024> first;
  Point(double p0, double q)
      : p(q), hit(std::log(q / p0)),
        miss(std::log((1 - 2 * q) / (1 - 2 * p0))) {
    Row r{1 - 2 * q, q, 0, q};
    for (int c = 0; c < 1024; ++c) {
      Block b{};
      for (int i = 0; i < 5; ++i) {
        int e = (c >> (2 * i)) & 3;
        for (int k = 0; k < 4; ++k)
          b[i][k] = r[e ^ k];
      }
      first[c] = combine(b);
    }
  }
  double eval(const std::vector<int> &codes, std::vector<Row> &nodes) const {
    for (size_t i = 0; i < codes.size(); ++i)
      nodes[i] = first[codes[i]];
    for (size_t n = codes.size(); n > 1; n /= 5)
      for (size_t i = 0; i < n; i += 5)
        nodes[i / 5] = combine(
            {nodes[i], nodes[i + 1], nodes[i + 2], nodes[i + 3], nodes[i + 4]});
    return entropy(nodes[0]);
  }
};
int main(int argc, char **argv) try {
  if (argc != 6)
    throw std::invalid_argument("LEVEL P0 GROUPS PER_GROUP SEED");
  int level = std::stoi(argv[1]), groups = std::stoi(argv[3]),
      per = std::stoi(argv[4]);
  double p0 = std::stod(argv[2]);
  uint64_t seed = std::stoull(argv[5]);
  if (level < 1 || level > 7 || groups < 2 || per < 1 || p0 <= 0 || p0 >= .5)
    throw std::invalid_argument("invalid sampling dimensions");
  int n = 1;
  for (int i = 0; i < level; ++i)
    n *= 5;
  std::mt19937_64 rng(seed);
  std::vector<int> codes(n / 5);
  std::vector<Row> nodes(n / 5);
  std::cout << std::setprecision(17) << "group,p,trees,score,weight,square\n";
  // Candidate grid is fixed around p0; every p reweights each physical tree.
  std::vector<double> ps;
  for (int i = -10; i <= 10; ++i)
    ps.push_back(p0 + i * 0.00001);
  std::vector<Point> pts;
  for (double p : ps)
    pts.emplace_back(p0, p);
  for (int g = 0; g < groups; ++g) {
    struct S {
      double a = 0, b = 0, c = 0;
    };
    std::vector<S> s(ps.size());
    for (int t = 0; t < per; ++t) {
      int m = 0;
      for (int &c : codes) {
        c = 0;
        for (int i = 0; i < 5; ++i) {
          double u = (rng() >> 11) * 0x1p-53;
          int e = u < 1 - 2 * p0 ? 0 : (u < 1 - p0 ? 1 : 3);
          c |= e << (2 * i);
          m += (e != 0);
        }
      }
      for (size_t j = 0; j < ps.size(); ++j) {
        double w = std::exp(m * pts[j].hit + (n - m) * pts[j].miss);
        auto &v = s[j];
        v.a += w * (pts[j].eval(codes, nodes) - 1);
        v.b += w;
        v.c += w * w;
      }
    }
    for (size_t j = 0; j < ps.size(); ++j)
      std::cout << g << ',' << ps[j] << ',' << per << ',' << s[j].a << ','
                << s[j].b << ',' << s[j].c << '\n';
  }
} catch (const std::exception &e) {
  std::cerr << e.what() << '\n';
  return 2;
}
