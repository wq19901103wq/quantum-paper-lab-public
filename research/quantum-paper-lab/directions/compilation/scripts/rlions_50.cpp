// Local X-chip planner with 8-gate temporal-difference learning.
// Independent implementation. This does not implement Schier et al.'s PPO.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;
constexpr int N = 50;
using Byte = unsigned char;
int q[N][N + 1], ngates;
struct Choice {
  int a, b, park, dest;
};
struct State {
  Byte idx[N]{}, stack[4][N]{}, size[4]{}, loc[N]{}, depth[N]{};
  int n = 0;
  int next(int i) const { return q[i][idx[i]]; }
  bool ready(int a) const { return next(a) >= 0 && next(next(a)) == a; }
  int dist(int a) const { return size[loc[a]] - depth[a] - 1; }
  void put(int a, int j) {
    stack[j][size[j]] = a;
    loc[a] = j;
    depth[a] = size[j]++;
  }
  void move(int i, int j, string* out) {
    put(stack[i][--size[i]], j);
    ++n;
    if (out) out->push_back("0123456789ab"[3 * i + j - (j > i)]);
  }
  // One ready pair at a time. park can ride in SPAM while exposing it.
  void gate(Choice c, string* out = nullptr) {
    auto [a, b, p, dest] = c;
    // clear compute except bottom if reused
    while (size[3] > 0 && !(size[3] == 1 && loc[a] == 3)) {
      int i = stack[3][size[3] - 1];
      int d = i == p ? 0 : 1 + (dest & 1);
      dest >>= 1;
      move(3, d, out);
    }
    for (int i : {a, b}) {
      int s = loc[i];
      if (s == 3) continue;
      if (s != 0)
        while (dist(i)) move(s, stack[s][size[s] - 1] == p ? 0 : 3 - s, out);
      move(s, 3, out);
    }
    ++idx[a];
    ++idx[b];
  }
};
// Rank candidate pairs by the number of intervening ions.
int cost(const State& s, int a, int b) {
  int x = s.dist(a), y = s.dist(b);
  if (s.loc[a] == s.loc[b]) return max(x, y) - 1;
  if (s.loc[a] * s.loc[b] == 2) return x + y + min(x, y);
  return x + y;
}
constexpr int F = 7;
using Vec = array<double, F>;
// Remaining cost relative to other states after the same number of gates.
Vec features(const State& s) {
  Vec x{};
  int count = 0, total = 0, ss = 0;
  for (int i = 0; i < N; ++i) {
    int h = s.idx[i];
    total += h;
    ss += h * h;
    int j = s.next(i);
    if (j < 0) continue;
    int d = s.dist(i), e = s.dist(j);
    int delta = s.loc[i] == s.loc[j] ? abs(d - e) : d + e;
    x[0] += delta;
    if (j < i && s.next(j) == i) {
      ++count;
      int c = cost(s, i, j);
      x[2] += max(0, 12 - c);
      x[3] += max(0, 4 - c);
      x[4] += max(0, 25 - c);
    }
    if (s.loc[i] == 3 && s.next(j) == i) x[5]++;
  }
  x[0] /= 20;
  x[1] = count;
  x[2] /= 6;
  x[3] /= 2;
  x[4] /= 15;
  x[6] = (ss - total * total / double(N)) / 20;
  return x;
}
double dot(const Vec& a, const Vec& b) {
  double sum = 0;
  for (int i = 0; i < F; i++) sum += a[i] * b[i];
  return sum;
}
struct Sample {
  Vec x;
  int moves;
};
using Path = vector<Sample>;
// Fit centered TD errors to state features with ridge regularization.
// Omit 50 gates at either boundary when updating the value function.
void learn(Vec& w, const Path& samples) {
  double m[F][F + 1] = {};
  Vec avg{};
  double mean = 0;
  const int offset = 8;
  int stop = samples.size() - N;
  for (int t = N; t < stop; t++) {
    const auto &a = samples[t], &b = samples[t + offset];
    double error = b.moves - a.moves + dot(w, b.x) - dot(w, a.x);
    mean += error;
    for (int i = 0; i < F; i++) {
      avg[i] += a.x[i];
      for (int j = 0; j < F; j++) m[i][j] += a.x[i] * a.x[j];
      m[i][F] += a.x[i] * error;
    }
  }
  for (int i = 0; i < F; i++) {
    for (int j = 0; j < F; j++) m[i][j] -= avg[i] * avg[j] / (stop - N);
    m[i][F] -= avg[i] * mean / (stop - N);
    m[i][i] += 150;
  }
  for (int i = 0; i < F; i++) {
    for (int j = F; j >= i; --j) m[i][j] /= m[i][i];
    for (int k = 0; k < F; k++)
      if (i != k)
        for (int j = F; j >= i; --j) m[k][j] -= m[k][i] * m[i][j];
  }
  for (int i = 0; i < F; i++) w[i] += 0.15 * m[i][F];
}
struct Node {
  State s;
  double val;
  int parent;
  uint64_t hash;
  Choice action;
  bool operator<(const Node& o) const { return val < o.val; }
};
// Keep diverse partial circuits. Ignore the exact storage order for pruning.
uint64_t hashstate(const State& s) {
  uint64_t h = 5;
  for (int i = 0; i < N; ++i)
    h = h * 123456791u + s.idx[i] * 4 + (s.loc[i] == 0) + (s.loc[i] == 3) * 2;
  return h;
}
string solve(State start, const Vec& w, Path& path, mt19937& rng) {
  constexpr int width = 96, K = 4;
  vector<vector<Node>> forest;
  vector<Node> beam{{start, 0, 0, 0, {}}}, all;
  for (int t = 0; t < ngates; t++) {
    all.clear();
    for (auto& node : beam) {
      auto& s = node.s;
      pair<int, int> cand[25];
      int m = 0;
      for (int i = 0; i < N; i++)
        if (s.next(i) > i && s.ready(i)) cand[m++] = {cost(s, i, s.next(i)), i};
      sort(cand, cand + m);
      for (int k = 0; k < min(K, m); k++) {
        int a = cand[k].second, b = s.next(a);
        if (s.loc[b] == 3 || (s.loc[a] != 3 && s.loc[a] == s.loc[b] && s.dist(b) < s.dist(a)) ||
            (s.loc[a] * s.loc[b] == 2 && s.dist(b) < s.dist(a)))
          swap(a, b);
        int p = -1, pc = 10000;
        if (!s.size[0])
          for (int j = 0; j < N; ++j)
            if (j != a && j != b && s.ready(j)) {
              bool exposed = s.loc[j] == 3 || (s.loc[j] == s.loc[a] && s.dist(j) < s.dist(a)) ||
                             (s.loc[j] == s.loc[b] && s.dist(j) < s.dist(b));
              if (!exposed) continue;
              int x = s.next(j);
              int D = s.loc[b] == s.loc[x] ? abs(s.dist(b) - s.dist(x)) : s.dist(x) + s.dist(b);
              if (D < pc) pc = D, p = j;
            }
        for (int r = 0; r < (p < 0 ? 1 : 2); ++r)
          for (int dest = 0; dest < (1 << s.size[3]); dest++) {
            State z = s;
            Choice action{a, b, r ? p : -1, dest};
            z.gate(action);
            double v =
                z.n + (t + 1 == ngates ? 0 : dot(w, features(z)) + double(rng()) / 4294967296.);
            all.push_back({z, v, int(&node - beam.data()), hashstate(z), action});
          }
      }
    }
    int n = min((int)all.size(), width * 4);
    if (n < int(all.size())) nth_element(all.begin(), all.begin() + n, all.end());
    sort(all.begin(), all.begin() + n);
    forest.push_back(std::move(beam));
    beam.clear();
    for (int i = 0; i < n && int(beam.size()) < width; i++) {
      bool seen = false;
      for (auto& b : beam)
        if (b.hash == all[i].hash) {
          seen = true;
          break;
        }
      if (!seen) beam.push_back(all[i]);
    }
  }
  // Trace the winning beam back, then materialize its actual moves.
  vector<Choice> choices(ngates);
  auto* cur = &beam.front();
  for (int t = ngates - 1; t >= 0; --t) {
    choices[t] = cur->action;
    cur = &forest[t][cur->parent];
  }
  string moves;
  for (auto c : choices) {
    path.push_back({features(start), start.n});
    start.gate(c, &moves);
  }
  return moves;
}
int main() {
  State s;
  for (int i = 0; i < N; i++) {
    int a;
    if (!(cin >> a) || a < 0 || a >= N) return 1;
    s.put(a, 2);
    fill(q[i], q[i] + N + 1, -1);
  }
  if (!(cin >> ngates) || ngates <= 2 * N || ngates > N * N / 2) return 1;
  int count[N]{};
  for (int g = 0; g < ngates; g++) {
    int a, b;
    if (!(cin >> a >> b) || a < 0 || a >= N || b < 0 || b >= N || a == b || count[a] >= N ||
        count[b] >= N)
      return 1;
    q[a][count[a]++] = b;
    q[b][count[b]++] = a;
  }
  unsigned seed;
  bool train;
  Vec w;
  if (!(cin >> seed >> train)) return 1;
  for (auto& x : w)
    if (!(cin >> x)) return 1;
  mt19937 rng(seed);
  Path path;
  auto actions = solve(s, w, path, rng);
  if (train) learn(w, path);
  cout.precision(17);
  cout << actions;
  for (auto x : w) cout << " " << x;
  cout << endl;
}
