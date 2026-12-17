// Fern quant-ph/0703258v3 Table III: exact third-level D5 orbit sum.
// Standard-library-only C++17, single thread. Rows are ordered I,X,Y,Z.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using Row = std::array<double, 4>;
using Joint = std::array<double, 64>;  // low logical bits: I,X,Z,Y
using Item = std::array<std::uint8_t, 5>;

struct Increment { int x, z; };

constexpr std::array<Increment, 5> increments() {
    std::array<Increment, 5> result{};
    constexpr char generator[5] = {'X','Z','Z','X','I'};
    for (int pos = 0; pos < 5; ++pos) {
        int sx = 0, sz = 0;
        for (int shift = 0; shift < 4; ++shift) {
            const char g = generator[(pos - shift + 5) % 5];
            if (g == 'Z') sx |= 1 << shift;
            if (g == 'X') sz |= 1 << shift;
        }
        // Total physical X/Z parities give the logical low bits.
        result[pos] = {1 + 4 * sx, 2 + 4 * sz};
    }
    return result;
}

constexpr auto increment = increments();

Joint apply(const Joint& a, int pos, const Row& r) {
    Joint b{};
    const int dx = increment[pos].x;
    const int dz = increment[pos].z;
    for (int t = 0; t < 64; ++t)
        b[t] = r[0] * a[t] + r[1] * a[t ^ dx]
             + r[2] * a[t ^ dx ^ dz] + r[3] * a[t ^ dz];
    return b;
}

Joint combine(const std::array<Row, 5>& rows) {
    Joint a{};
    a[0] = 1.0;
    for (int pos = 0; pos < 5; ++pos) a = apply(a, pos, rows[pos]);
    return a;
}

long double conditional_entropy(const Joint& a) {
    long double result = 0.0L;
    for (int start = 0; start < 64; start += 4) {
        const long double total = static_cast<long double>(a[start])
            + a[start + 1] + a[start + 2] + a[start + 3];
        if (!(total > 0.0L)) continue;
        for (int j = 0; j < 4; ++j) {
            const long double v = a[start + j];
            if (v > 0.0L) result += v * std::log2(total / v);
        }
    }
    return result;
}

struct Orbit {
    Item item;
    std::uint8_t multiplicity;
};

class OrbitTable {
public:
    explicit OrbitTable(int classes) : n(classes) {
        int total = 1;
        for (int i = 0; i < 5; ++i) total *= n;
        std::vector<std::uint8_t> seen(total, 0);
        for (int code = 0; code < total; ++code) {
            if (seen[code]) continue;
            Item item = decode(code);
            std::set<Item> images;
            for (int reflection : {1, -1}) {
                for (int shift = 0; shift < 5; ++shift) {
                    Item image{};
                    for (int i = 0; i < 5; ++i)
                        image[i] = item[(reflection * i + shift + 10) % 5];
                    images.insert(image);
                }
            }
            for (const Item& image : images) seen[encode(image)] = 1;
            orbits.push_back({item, static_cast<std::uint8_t>(images.size())});
        }
    }

    const std::vector<Orbit>& entries() const { return orbits; }

private:
    int n;
    std::vector<Orbit> orbits;

    Item decode(int code) const {
        Item item{};
        // Most significant base-n digit is position zero; Python's product
        // enumeration and this loop therefore discover the same minimum reps.
        for (int pos = 4; pos >= 0; --pos) {
            item[pos] = static_cast<std::uint8_t>(code % n);
            code /= n;
        }
        return item;
    }

    int encode(const Item& item) const {
        int code = 0;
        for (std::uint8_t v : item) code = code * n + v;
        return code;
    }
};

struct Answer { long double entropy, mass; };

// long double can be just double on ARM. Compensate the long sums.
struct Accumulator {
    long double value=0, correction=0;
    void add(long double x) {
        const auto corrected=x-correction;
        const auto next=value+corrected;
        correction=(next-value)-corrected;
        value=next;
    }
};

Answer entropy(const std::vector<Row>& posteriors,
               const std::vector<double>& weights,
               const OrbitTable& table) {
    Accumulator result, mass;
    for (const Orbit& orbit : table.entries()) {
        std::array<Row, 5> rows{};
        long double branch = orbit.multiplicity;
        for (int pos = 0; pos < 5; ++pos) {
            const int index = orbit.item[pos];
            rows[pos] = posteriors[index];
            branch *= weights[index];
        }
        const Joint joint = combine(rows);
        mass.add(branch);
        result.add(branch * conditional_entropy(joint));
    }
    return {result.value, mass.value};
}

int block_mode() {
    std::array<Row, 5> rows{};
    for (Row& row : rows)
        for (double& v : row) if (!(std::cin >> v)) return 2;
    const Joint joint = combine(rows);
    std::cout << std::setprecision(17);
    for (double v : joint) std::cout << v << ' ';
    std::cout << '\n';
    return 0;
}

// Lower bound at the lower rounding edge. Every product rounds toward zero.
// H(L|S) is homogeneous and nondecreasing in each unnormalized joint mass:
// d H / d a_j = log2(sum(a)/a_j) >= 0. Missing mass is never renormalized.
using U = std::uint64_t;
using Wide = __uint128_t;
constexpr U unit=U(1)<<61;
using FixedRow=std::array<U,4>;

U product(U a,U b) { return Wide(a)*b >> 61; }

// Round v log2(mass/v) down. Use ln(t)=2 atanh((t-1)/(t+1))
// after extracting powers of two, and an upper bound on ln(2).
U lower_term(U v,U mass,U ln2_upper) {
    if (!v) return 0;
    U x=v, value=0;
    while (2*x<=mass) { x*=2; value+=v; }
    U z=Wide(mass-x)*unit/(mass+x);
    U square=product(z,z), sum=0;
    for (U j=1;j<41 && z;j+=2) {
        sum+=z/j;
        z=product(z,square);
    }
    return value+Wide(2*sum)*v/ln2_upper;
}

int lower_mode() {
    U ln2_upper;
    std::array<U,20> weights;
    std::array<FixedRow,20> rows;
    if (!(std::cin>>ln2_upper) || ln2_upper<unit/2 || ln2_upper>unit) return 2;
    U total=0;
    for (int i=0;i<20;++i) {
        if (!(std::cin>>weights[i]) || weights[i]>unit-total) return 2;
        total+=weights[i];
        U remaining=unit;
        for (U& x:rows[i]) {
            if (!(std::cin>>x) || x>remaining) return 2;
            remaining-=x;
        }
    }
    OrbitTable table(20);
    Wide sum=0;
    for (const auto& orbit:table.entries()) {
        std::array<U,64> a{};
        U branch=unit;
        a[0]=unit;
        for (int pos=0;pos<5;++pos) {
            const int index=orbit.item[pos];
            branch=product(branch,weights[index]);
            const auto& r=rows[index];
            const int dx=increment[pos].x, dz=increment[pos].z;
            std::array<U,64> next;
            for (int t=0;t<64;++t)
                next[t]=(Wide(r[0])*a[t]+Wide(r[1])*a[t^dx]
                         +Wide(r[2])*a[t^dx^dz]+Wide(r[3])*a[t^dz]) >> 61;
            a=next;
        }
        U entropy=0;
        for (int k=0;k<64;k+=4) {
            U mass=a[k]+a[k+1]+a[k+2]+a[k+3];
            for (int j=k;j<k+4;++j) entropy+=lower_term(a[j],mass,ln2_upper);
        }
        sum+=Wide(branch)*entropy*orbit.multiplicity;
    }
    std::cout<<static_cast<U>(sum>>61)<<"\n";
    return 0;
}

int main(int argc, char** argv) {
    if (argc == 2 && std::string(argv[1]) == "--block") return block_mode();
    if (argc == 2 && std::string(argv[1]) == "--lower") return lower_mode();
    if (argc != 1) return 2;
    try {
        OrbitTable table(20);
        int n;
        while (std::cin >> n) {
            if (n != 20) return 2;
            std::vector<double> weights(n);
            std::vector<Row> posteriors(n);
            for (int i = 0; i < n; ++i) {
                if (!(std::cin >> weights[i])) return 2;
                for (double& v : posteriors[i]) if (!(std::cin >> v)) return 2;
                if (!(weights[i] >= 0.0)) return 2;
            }
            const Answer answer = entropy(posteriors, weights, table);
            std::cout << std::setprecision(17) << answer.entropy << ' '
                      << answer.mass << ' ' << table.entries().size() << std::endl;
        }
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
