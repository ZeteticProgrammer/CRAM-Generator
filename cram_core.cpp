#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <exception>
#include <limits>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(_WIN32)
#define CRAM_API extern "C" __declspec(dllexport)
#else
#define CRAM_API extern "C" __attribute__((visibility("default")))
#endif

namespace {

constexpr int DIRS[6][3] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
constexpr int OPP[6] = {1, 0, 3, 2, 5, 4};

int bit_count(int x) {
    return __builtin_popcount(static_cast<unsigned int>(x));
}

const std::array<int, 12> SYS = [] {
    std::array<int, 12> a{};
    int q = 0;
    for (int base : {3, 12, 48}) {
        for (int d = 0; d < 6; ++d) {
            if (((base >> d) & 1) == 0) {
                a[q++] = 63 ^ (base | (1 << d));
            }
        }
    }
    return a;
}();

const std::array<int, 64> CNT = [] {
    std::array<int, 64> a{};
    for (int i = 0; i < 64; ++i) {
        a[i] = bit_count(i);
    }
    return a;
}();

const std::array<int, 4096> BEST = [] {
    std::array<int, 4096> a{};
    a.fill(-1);
    for (int c = 0; c < 64; ++c) {
        for (int k = 0; k < 64; ++k) {
            int top = -1;
            for (int r = 0; r < 12; ++r) {
                if (SYS[r] & c) {
                    int v = CNT[k & ~SYS[r]];
                    if (v > top) {
                        top = v;
                        a[c * 64 + k] = r;
                    }
                }
            }
        }
    }
    return a;
}();

const std::array<int, 4096> PICK = [] {
    std::array<int, 4096> a{};
    a.fill(-1);
    std::vector<int> shapes;

    auto pairs = [](int m) {
        int p = 0;
        for (int x : {3, 12, 48}) {
            if ((m & x) == x) {
                ++p;
            }
        }
        return p;
    };

    for (int m = 0; m < 64; ++m) {
        int c = CNT[m], p = pairs(m);
        if (c > 4 || (c == 4 && p == 2) || (c == 3 && p == 1) || (c == 2 && p == 0)) {
            shapes.push_back(m);
        }
    }

    std::stable_sort(shapes.begin(), shapes.end(), [](int a, int b) { return CNT[a] < CNT[b]; });

    for (int r = 0; r < 64; ++r) {
        for (int b = 0; b < 64; ++b) {
            for (int m : shapes) {
                if ((m & r) == r && !(m & b)) {
                    a[r * 64 + b] = m;
                    break;
                }
            }
        }
    }
    return a;
}();

// booster shapes: corner and pipe (2 faces), tee (3), omni (6)
const std::array<int, 4096> BPICK = [] {
    std::array<int, 4096> a{};
    a.fill(-1);
    std::vector<int> shapes;

    for (int m = 0; m < 64; ++m) {
        bool pair = ((m & 3) == 3) || ((m & 12) == 12) || ((m & 48) == 48);
        int missing = 63 ^ m;
        bool corner4 = CNT[m] == 4 &&
                       !((missing & 3) == 3) &&
                       !((missing & 12) == 12) &&
                       !((missing & 48) == 48);
        if ((CNT[m] == 2 && pair) ||
            (CNT[m] == 3 && pair) ||
            corner4 ||
            m == 63) {
            shapes.push_back(m);
        }
    }

    std::stable_sort(shapes.begin(), shapes.end(), [](int a, int b) { return CNT[a] < CNT[b]; });

    for (int r = 0; r < 64; ++r) {
        for (int b = 0; b < 64; ++b) {
            for (int m : shapes) {
                if ((m & r) == r && !(m & b)) {
                    a[r * 64 + b] = m;
                    break;
                }
            }
        }
    }
    return a;
}();

constexpr int BOOST = -2;        // cell value of a chamber booster in the search state
constexpr int BOOST_REWARD = 8;  // search reward per required booster that is connected

struct Orbit {
    std::vector<int> cells, ks, allowed;
    bool noCon = false, lock = false;
    int required_label = -1; // base section label for a mandatory outlet orbit
};

struct Service {
    int cell, section, mask;
};

struct Net {
    bool valid = false;
    int len = 0, root = -1, id = -1;
};

struct Wiring {
    std::vector<int> type, ori, face, own;
    bool valid = false;
};

struct Score {
    int c = 0, lo = 0;
    double s = 0;
};

class Engine {
public:
    int X, Y, Z, S, tol, iters, sym, area_size, n;
    bool center, hard, AREA, round_shape, LOCK, PATTERN = false;

    // Shape editor: when EDIT is on, the placed blocks ARE the volume.
    bool EDIT = false;
    std::vector<uint8_t> shapeV;

    int it = 0, skip_until = 0, best_p = 0;
    double cur = 0;
    std::mt19937_64 rng;

    std::vector<int> nb, g, areaM, orbitOf, cm, st, live, conM, owner, stamp, tmp, comp, queue;
    std::vector<int> choice, sec, pts, compM, touched;
    std::vector<int> outlet_pattern, required_outlet, required_face, required_count, mutable_orbits;
    std::vector<Orbit> orbits;
    std::vector<std::array<int, 12>> ROT;
    std::vector<std::array<int, 6>> DP;
    std::vector<std::vector<int>> LAB;
    std::vector<int> bestB;
    std::vector<Net> nets;
    std::vector<int> best_pts;
    Wiring best_w;
    int ver = 0;
    std::vector<int> need, bcount, bsec, bpar, breq, bblk, best_boost;

    bool equal = false;
    std::vector<uint8_t> dropped;
    std::vector<int> links, cown, best_cc;
    bool USE_BOOST = false;

    Engine(int x, int y, int z, int sections, int tolerance, int iterations, int symmetry,
           bool center_, bool hard_, int outlet, bool circle,
           const std::vector<int>& pattern, const std::vector<int>& boosters,
           const std::vector<int>& shape = std::vector<int>{})
        : X(x), Y(y), Z(z), S(sections), tol(tolerance), iters(iterations), sym(symmetry),
          area_size(outlet), n(x * y * z), center(center_), hard(sections > 1 && hard_),
          AREA(outlet > 0), round_shape(circle),
          LOCK(sections == 1 && center_), outlet_pattern(pattern), rng(std::random_device{}()) {
        if (X < 1 || Y < 1 || Z < 1) {
            throw std::runtime_error("Volume dimensions must be positive.");
        }
        if (sym == 5 && X != Y) {
            throw std::runtime_error("Rotation 90° requires X = Y.");
        }
        if (S < 1) {
            throw std::runtime_error("Sections must be a whole number, 1 or more.");
        }
        if (sym && S > 1 && (S % 2)) {
            throw std::runtime_error("With symmetry, the number of sections must be 1 or even.");
        }
        if (area_size < 0 || area_size > std::min(X, Y)) {
            throw std::runtime_error("Outlet area size must be a whole number from 0 to min(X, Y).");
        }
        if (area_size && sym && (((X - area_size) % 2) || ((Y - area_size) % 2))) {
            throw std::runtime_error("With symmetry the outlet area must be exactly centered: X−N and Y−N must be even.");
        }

        need = boosters;
        if (need.empty()) {
            need.assign(S, 0);
        }
        if ((int)need.size() != S) {
            throw std::runtime_error("Booster counts must be given for every section.");
        }
        for (int v : need) {
            if (v < 0 || v > 20) {
                throw std::runtime_error("Each section takes 0 to 20 boosters.");
            }
            if (v) {
                USE_BOOST = true;
            }
        }

        // Empty shape data -> Square / Circle exactly as before.
        EDIT = !shape.empty();
        if (EDIT) {
            if ((int)shape.size() != n) {
                throw std::runtime_error("The editor shape does not match X×Y×Z.");
            }
            int count = 0;
            for (int v : shape) {
                if (v != 0 && v != 1) {
                    throw std::runtime_error("Editor shape cells must be 0 or 1.");
                }
                count += v;
            }
            if (!count) {
                throw std::runtime_error("The editor shape is empty. Place at least one block.");
            }
            shapeV.assign(shape.begin(), shape.end());
        }
        setup();
    }

    int rnd(int k) {
        if (k <= 1) {
            return 0;
        }
        return static_cast<int>(rng() % static_cast<uint64_t>(k));
    }

    double rnd01() {
        return std::ldexp(static_cast<double>(rng() >> 11), -53);
    }

    void transform_xy(int k, int x, int y, int &u, int &v) const {
        switch (sym) {
            case 0:
                u = x;
                v = y;
                break;
            case 1:
                if (k == 0) {
                    u = x;
                    v = y;
                } else {
                    u = X - 1 - x;
                    v = y;
                }
                break;
            case 2:
                if (k == 0) {
                    u = x;
                    v = y;
                } else {
                    u = x;
                    v = Y - 1 - y;
                }
                break;
            case 3:
                if (k == 0) {
                    u = x;
                    v = y;
                } else if (k == 1) {
                    u = X - 1 - x;
                    v = y;
                } else if (k == 2) {
                    u = x;
                    v = Y - 1 - y;
                } else {
                    u = X - 1 - x;
                    v = Y - 1 - y;
                }
                break;
            case 4:
                if (k == 0) {
                    u = x;
                    v = y;
                } else {
                    u = X - 1 - x;
                    v = Y - 1 - y;
                }
                break;
            default:
                if (k == 0) {
                    u = x;
                    v = y;
                } else if (k == 1) {
                    u = X - 1 - y;
                    v = x;
                } else if (k == 2) {
                    u = X - 1 - x;
                    v = Y - 1 - y;
                } else {
                    u = y;
                    v = Y - 1 - x;
                }
                break;
        }
    }

    std::vector<std::array<int, 6>> direction_maps() const {
        std::vector<std::array<int, 6>> maps;
        auto add = [&](std::array<int, 6> a) { maps.push_back(a); };
        switch (sym) {
            case 0:
                add({0, 1, 2, 3, 4, 5});
                break;
            case 1:
                add({0, 1, 2, 3, 4, 5});
                add({1, 0, 2, 3, 4, 5});
                break;
            case 2:
                add({0, 1, 2, 3, 4, 5});
                add({0, 1, 3, 2, 4, 5});
                break;
            case 3:
                add({0, 1, 2, 3, 4, 5});
                add({1, 0, 2, 3, 4, 5});
                add({0, 1, 3, 2, 4, 5});
                add({1, 0, 3, 2, 4, 5});
                break;
            case 4:
                add({0, 1, 2, 3, 4, 5});
                add({1, 0, 3, 2, 4, 5});
                break;
            default:
                add({0, 1, 2, 3, 4, 5});
                add({2, 3, 1, 0, 4, 5});
                add({1, 0, 3, 2, 4, 5});
                add({3, 2, 0, 1, 4, 5});
                break;
        }
        return maps;
    }

    bool inside(int x, int y) const {
        if (!round_shape) {
            return true;
        }
        double dx = (x - (X - 1) / 2.0) / (X / 2.0), dy = (y - (Y - 1) / 2.0) / (Y / 2.0);
        return dx * dx + dy * dy <= 1.0;
    }

    // Editor blocks define the volume outright; otherwise the preset footprint is used.
    bool exists(int i) const {
        if (EDIT) {
            return shapeV[i] != 0;
        }
        return inside(i % X, (i / X) % Y);
    }

    bool mid(int a, int len) const {
        return a == (len - 1) / 2 || a == len / 2;
    }

    // outlet_pattern: triples (cell, outward direction, section 1..S) on any face of the volume
    void configure_outlet_pattern() {
        PATTERN = !outlet_pattern.empty();
        required_outlet.assign(n, 0);
        required_face.assign(n, 0);
        required_count.assign(S, 0);
        if (!PATTERN) {
            return;
        }
        if (outlet_pattern.size() % 3) {
            throw std::runtime_error("Invalid outlet pattern data.");
        }
        for (size_t i = 0; i < outlet_pattern.size(); i += 3) {
            int c = outlet_pattern[i], d = outlet_pattern[i + 1], v = outlet_pattern[i + 2];
            if (c < 0 || c >= n || d < 0 || d > 5 || v < 1 || v > S || orbitOf[c] < 0) {
                throw std::runtime_error("An outlet pattern cell is outside the shape or has an invalid section.");
            }
            if (nb[c * 6 + d] >= 0) {
                throw std::runtime_error("An outlet must be on an outer face of the volume.");
            }
            if (required_outlet[c] && required_outlet[c] != v) {
                throw std::runtime_error("One cell cannot be an outlet of two different sections.");
            }
            if (!required_outlet[c]) {
                ++required_count[v - 1];
            }
            required_outlet[c] = v;
            required_face[c] |= 1 << d;
        }
        for (int s = 0; s < S; ++s) {
            if (required_count[s] == 0) {
                throw std::runtime_error("Every section must have at least one mandatory outlet cell. Missing section " +
                                         std::to_string(s + 1) + ".");
            }
        }
        for (Orbit &o : orbits) {
            for (size_t a = 0; a < o.cells.size(); ++a) {
                int c = o.cells[a], v = required_outlet[c];
                if (!v) {
                    continue;
                }
                if (o.noCon) {
                    throw std::runtime_error("A mandatory outlet lies on a symmetry-locked cell that cannot belong to a section.");
                }
                int k = o.ks[a], base = -1;
                for (int l = 0; l < S; ++l) {
                    if (LAB[k][l] == v - 1) {
                        base = l;
                        break;
                    }
                }
                if (base < 0 || (o.required_label >= 0 && o.required_label != base)) {
                    throw std::runtime_error("The outlet pattern does not match the selected symmetry. Enable automatic symmetry while editing.");
                }
                o.required_label = base;
            }
        }
        // every symmetric copy of a mandatory cell must be marked with the mapped section and face
        for (const Orbit &o : orbits) {
            if (o.required_label < 0) {
                continue;
            }
            for (size_t a = 0; a < o.cells.size(); ++a) {
                int c = o.cells[a];
                if (required_outlet[c] != LAB[o.ks[a]][o.required_label] + 1) {
                    throw std::runtime_error("The outlet pattern does not match the selected symmetry. Enable automatic symmetry while editing.");
                }
                for (size_t q = 0; q < o.cells.size(); ++q) {
                    int mapped = 0;
                    for (int d = 0; d < 6; ++d) {
                        if ((required_face[o.cells[q]] >> DP[o.ks[q]][d]) & 1) {
                            mapped |= 1 << DP[o.ks[a]][d];
                        }
                    }
                    if (mapped != required_face[c]) {
                        throw std::runtime_error("The outlet faces do not match the selected symmetry. Enable automatic symmetry while editing.");
                    }
                }
            }
        }
        mutable_orbits.clear();
        for (int j = 0; j < (int)orbits.size(); ++j) {
            if (orbits[j].required_label < 0) {
                mutable_orbits.push_back(j);
            }
        }
    }

    // starting connector paths that join all outlets of each section
    void seed_pattern() {
        std::vector<int> claimed = required_outlet, joined(n, 0);
        for (int v = 1; v <= S; ++v) {
            bool first = true;
            for (int c = 0; c < n; ++c) {
                if (required_outlet[c] != v) {
                    continue;
                }
                if (first) {
                    joined[c] = v;
                    first = false;
                    continue;
                }
                std::vector<int> from(n, -2), q{c};
                from[c] = -1;
                int hit = -1;
                for (size_t h = 0; h < q.size() && hit < 0; ++h) {
                    for (int d = 0; d < 6; ++d) {
                        int m = nb[q[h] * 6 + d];
                        if (m < 0 || from[m] != -2 || (claimed[m] && claimed[m] != v)) {
                            continue;
                        }
                        from[m] = q[h];
                        if (joined[m] == v) {
                            hit = m;
                            break;
                        }
                        q.push_back(m);
                    }
                }
                for (int x = hit; x >= 0; x = from[x]) {
                    joined[x] = v;
                    int oi = orbitOf[x];
                    const Orbit &o = orbits[oi];
                    for (size_t a = 0; a < o.cells.size(); ++a) {
                        if (o.cells[a] == x) {
                            for (int l = 0; l < S; ++l) {
                                if (LAB[o.ks[a]][l] == v - 1) {
                                    put(oi, 2 + l);
                                    for (size_t e = 0; e < o.cells.size(); ++e) {
                                        claimed[o.cells[e]] = LAB[o.ks[e]][l] + 1;
                                    }
                                    break;
                                }
                            }
                            break;
                        }
                    }
                }
            }
        }
        for (int j = 0; j < (int)orbits.size(); ++j) {
            if (orbits[j].required_label >= 0) {
                put(j, 2 + orbits[j].required_label);
            }
        }
    }

    void setup() {
        const int Tn = (sym == 3 || sym == 5) ? 4 : ((sym == 1 || sym == 2 || sym == 4) ? 2 : 1);
        auto maps = direction_maps();
        ROT.resize(Tn);
        DP = maps;

        for (int k = 0; k < Tn; ++k) {
            for (int r = 0; r < 12; ++r) {
                int rotated = 0;
                for (int d = 0; d < 6; ++d) {
                    rotated |= ((SYS[r] >> d) & 1) << maps[k][d];
                }
                int ri = -1;
                for (int q = 0; q < 12; ++q) {
                    if (SYS[q] == rotated) {
                        ri = q;
                        break;
                    }
                }
                ROT[k][r] = ri;
            }
        }

        LAB.assign(Tn, std::vector<int>(S));
        for (int k = 0; k < Tn; ++k) {
            for (int l = 0; l < S; ++l) {
                int value;
                if (S == 1) {
                    value = 0;
                } else if (Tn == 4 && S % 4 == 0) {
                    int tail = (sym == 5) ? ((l % 4 + k) % 4) : ((l % 4) ^ k);
                    value = l - l % 4 + tail;
                } else {
                    value = l ^ (k & 1);
                }
                LAB[k][l] = value;
            }
        }
        for (int k = 0; k < Tn; ++k) {
            for (int l = 0; l < S; ++l) {
                if (need[LAB[k][l]] != need[l]) {
                    throw std::runtime_error("Sections that are symmetric copies of each other must have the same gauge.");
                }
            }
        }

        // An editor shape must be invariant under the selected symmetry,
        // otherwise orbits would reference blocks that were never placed.
        if (EDIT) {
            for (int z = 0; z < Z; ++z) {
                for (int y = 0; y < Y; ++y) {
                    for (int x = 0; x < X; ++x) {
                        int i = x + X * (y + Y * z);
                        if (!shapeV[i]) {
                            continue;
                        }
                        for (int k = 0; k < Tn; ++k) {
                            int u, v;
                            transform_xy(k, x, y, u, v);
                            if (!shapeV[u + X * (v + Y * z)]) {
                                throw std::runtime_error("The editor shape must be symmetric for the selected symmetry mode. Keep automatic symmetry enabled in the shape editor.");
                            }
                        }
                    }
                }
            }
        }

        bsec.assign(n, -1);
        bpar.assign(n, -1);
        breq.assign(n, 0);
        bblk.assign(n, 0);
        bcount.assign(S, 0);
        nb.assign(n * 6, -1);
        g.assign(n, -1);
        std::vector<uint8_t> seen(n, 0);

        for (int z = 0; z < Z; ++z) {
            for (int y = 0; y < Y; ++y) {
                for (int x = 0; x < X; ++x) {
                    int i = x + X * (y + Y * z);
                    if (!exists(i)) {
                        continue;
                    }
                    for (int d = 0; d < 6; ++d) {
                        int u = x + DIRS[d][0], v = y + DIRS[d][1], w = z + DIRS[d][2];
                        if (u >= 0 && u < X && v >= 0 && v < Y && w >= 0 && w < Z) {
                            int j = u + X * (v + Y * w);
                            if (exists(j)) {
                                nb[i * 6 + d] = j;
                            }
                        }
                    }
                    if (seen[i]) {
                        continue;
                    }
                    Orbit o;
                    for (int r = 0; r < 12; ++r) {
                        o.allowed.push_back(r);
                    }
                    for (int k = 0; k < Tn; ++k) {
                        int u, v;
                        transform_xy(k, x, y, u, v);
                        int j = u + X * (v + Y * z);
                        if (j == i) {
                            std::vector<int> filtered;
                            for (int r : o.allowed) {
                                if (ROT[k][r] == r) {
                                    filtered.push_back(r);
                                }
                            }
                            o.allowed.swap(filtered);
                            for (int s = 0; s < S; ++s) {
                                if (LAB[k][s] != s) {
                                    o.noCon = true;
                                }
                            }
                        }
                        if (!seen[j]) {
                            seen[j] = 1;
                            o.cells.push_back(j);
                            o.ks.push_back(k);
                        }
                    }
                    orbits.push_back(std::move(o));
                }
            }
        }

        areaM.assign(n, 0);
        orbitOf.assign(n, -1);
        for (int j = 0; j < (int)orbits.size(); ++j) {
            for (int i : orbits[j].cells) {
                orbitOf[i] = j;
            }
        }
        if (AREA) {
            int y0 = (Y - area_size) >> 1, x0 = (X - area_size) >> 1;
            int area_cells = 0;
            for (int y = y0; y < y0 + area_size; ++y) {
                for (int x = x0; x < x0 + area_size; ++x) {
                    int i = x + X * (y + Y * (Z - 1));
                    int oi = orbitOf[i];
                    if (oi >= 0 &&
                        std::find(orbits[oi].cells.begin(), orbits[oi].cells.end(), i) != orbits[oi].cells.end()) {
                        areaM[i] = 1;
                        ++area_cells;
                    }
                }
            }
            if (area_cells < S) {
                throw std::runtime_error("The outlet area has only " + std::to_string(area_cells) +
                                         " cells, but there are " + std::to_string(S) + " sections. Increase the area.");
            }
        }
        configure_outlet_pattern();

        int top_start = X * Y * (Z - 1), top_count = 0;
        for (const auto &o : orbits) {
            if (!o.cells.empty() && o.cells[0] >= top_start) {
                top_count += (int)o.cells.size();
            }
        }
        if (!PATTERN && S > top_count) {
            throw std::runtime_error("There cannot be more sections than cells in the top layer.");
        }
        cm.assign(n, 0);
        for (auto &o : orbits) {
            o.lock = LOCK;
            if (o.lock) {
                o.lock = false;
                for (int i : o.cells) {
                    if (i >= top_start && mid(i % X, X) && mid((i / X) % Y, Y)) {
                        o.lock = true;
                        break;
                    }
                }
            }
            if (o.lock) {
                for (int i : o.cells) {
                    cm[i] = 1;
                }
            }
        }

        st.assign(orbits.size(), 0);
        live.assign(n, 0);
        conM.assign(4 * S, 0);
        owner.assign(n, -1);
        stamp.assign(n, 0);
        tmp.assign(n, 0);
        comp.assign(n, -1);
        queue.resize(n);
        choice.assign(orbits.size(), -1);
        sec.assign(orbits.size(), 0);
        pts.assign(S, 0);
        compM.assign(4, 0);
        nets.resize(S);
        if (hard) {
            build_bestb();
        }
        for (int j = 0; j < (int)orbits.size(); ++j) {
            double r = rnd01();
            int label = std::min(S - 1, (orbits[j].cells[0] % (X * Y)) * S / (X * Y));
            put(j, r < .2 ? 2 + label : (r < .65 ? 1 : 0));
        }
        if (PATTERN) {
            seed_pattern();
        } else if (AREA) {
            std::vector<int> candidates;
            for (int j = 0; j < (int)orbits.size(); ++j) {
                auto &o = orbits[j];
                bool has = false;
                for (int i : o.cells) {
                    if (areaM[i]) {
                        has = true;
                        break;
                    }
                }
                if (!o.noCon && has) {
                    candidates.push_back(j);
                }
            }
            for (int i = (int)candidates.size() - 1; i > 0; --i) {
                std::swap(candidates[i], candidates[rnd(i + 1)]);
            }
            std::vector<uint8_t> covered(S, 0);
            int covered_count = 0;
            for (int j : candidates) {
                if (covered_count >= S) {
                    break;
                }
                auto &o = orbits[j];
                int label = -1;
                for (int l = 0; l < S && label < 0; ++l) {
                    bool okay = true;
                    for (int k : o.ks) {
                        if (covered[LAB[k][l]]) {
                            okay = false;
                            break;
                        }
                    }
                    if (okay) {
                        label = l;
                    }
                }
                if (label < 0) {
                    continue;
                }
                for (int k : o.ks) {
                    int v = LAB[k][label];
                    if (!covered[v]) {
                        covered[v] = 1;
                        ++covered_count;
                    }
                }
                int xy = o.cells[0] % (X * Y);
                for (int z = 0; z < Z; ++z) {
                    put(orbitOf[xy + z * X * Y], 2 + label);
                }
            }
        }
        evaluate();
        cur = score().s;
        it = 0;
        best_p = 0;
        best_w.valid = false;
        best_pts.clear();
    }

    void build_bestb() {
        bestB.assign(262144, -1);
        for (int c = 1; c < 64; ++c) {
            for (int k = 0; k < 64; ++k) {
                for (int bad = 0; bad < 64; ++bad) {
                    if (bad & ~k) {
                        continue;
                    }
                    int top = -1;
                    int *slot = &bestB[(c * 64 + k) * 64 + bad];
                    for (int r = 0; r < 12; ++r) {
                        int m = SYS[r];
                        if ((m & c) && (m & bad) == bad) {
                            int v = CNT[k & ~m];
                            if (v > top) {
                                top = v;
                                *slot = r;
                            }
                        }
                    }
                }
            }
        }
    }

    void put(int j, int value) {
        Orbit &o = orbits[j];
        if (o.required_label >= 0) {
            value = 2 + o.required_label;
        } else if (o.lock) {
            value = 2;
        }
        if (o.noCon && value) {
            value = 0;
        }
        st[j] = value;
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int v = value > 1 ? 2 + LAB[o.ks[a]][value - 2] : value;
            g[o.cells[a]] = v;
        }
    }

    void masks(const Orbit &o) {
        for (int t : touched) {
            conM[t] = 0;
        }
        touched.clear();
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int cell = o.cells[a], mask = 0;
            for (int d = 0; d < 6; ++d) {
                int m = nb[cell * 6 + d];
                if (m < 0) {
                    continue;
                }
                if (g[m] == 0) {
                    if (!equal || !dropped[m]) {
                        mask |= 1 << d;
                    }
                } else if (live[m]) {
                    int t = a * S + live[m] - 1;
                    if (!conM[t]) {
                        touched.push_back(t);
                    }
                    conM[t] |= 1 << d;
                }
            }
            compM[a] = mask;
        }
    }

    int gain(const Orbit &o, int s, int r) {
        int sum = 0;
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int k = o.ks[a], ri = ROT[k][r];
            if (ri < 0) {
                return -1;
            }
            int m = SYS[ri];
            if (!(conM[a * S + LAB[k][s]] & m)) {
                return -1;
            }
            sum += CNT[compM[a] & ~m];
        }
        return sum;
    }

    void add(const Orbit &o, int s, int r, int sign) {
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int k = o.ks[a], ri = ROT[k][r];
            if (ri < 0) {
                continue;
            }
            pts[LAB[k][s]] += sign * CNT[compM[a] & ~SYS[ri]];
        }
    }

    // true if no connection face of the dispenser touches a connector of another section
    bool single_route(const Orbit &o, int s, int r) const {
        for (int t : touched) {
            int a = t / S, l = t % S, k = o.ks[a], ri = ROT[k][r];
            if (ri < 0 || (l != LAB[k][s] && (conM[t] & SYS[ri]))) {
                return false;
            }
        }
        return true;
    }

    int hard_gain(const Orbit &o, int s, int r, bool commit) {
        ++ver;
        int sum = 0;
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int cell = o.cells[a], k = o.ks[a], sa = LAB[k][s], ri = ROT[k][r];
            if (ri < 0) {
                return -1;
            }
            int m = SYS[ri];
            if (!(conM[a * S + sa] & m)) {
                return -1;
            }
            if (!single_route(o, s, r)) {
                return -1;
            }
            int pk = compM[a] & ~m;
            for (int d = 0; d < 6; ++d) {
                if ((pk >> d) & 1) {
                    int c = nb[cell * 6 + d];
                    if (commit) {
                        owner[c] = sa;
                        continue;
                    }
                    if (owner[c] >= 0 && owner[c] != sa) {
                        return -1;
                    }
                    if (stamp[c] == ver && tmp[c] != sa) {
                        return -1;
                    }
                    stamp[c] = ver;
                    tmp[c] = sa;
                }
            }
            sum += CNT[pk];
        }
        return sum;
    }

    bool owned_by(const Orbit &o, int s, int r) {
        if (!single_route(o, s, r)) {
            return false;
        }
        for (int a = 0; a < (int)o.cells.size(); ++a) {
            int cell = o.cells[a], k = o.ks[a], sa = LAB[k][s], pk = compM[a] & ~SYS[ROT[k][r]];
            for (int d = 0; d < 6; ++d) {
                if ((pk >> d) & 1) {
                    if (owner[nb[cell * 6 + d]] != sa) {
                        return false;
                    }
                }
            }
        }
        return true;
    }

    int opp_dir(int d) const {
        return OPP[d];
    }

    // try to connect one booster cell to section s; returns the direction to its parent or -1
    int boost_link(int c, int s, int &blk) const {
        blk = 0;
        for (int d = 0; d < 6; ++d) {
            int m = nb[c * 6 + d];
            if (m < 0) {
                continue;
            }
            if (live[m] && live[m] != s + 1) {
                blk |= 1 << d;
            } else if (g[m] == BOOST && bsec[m] >= 0 && bsec[m] != s) {
                if (BPICK[breq[m] * 64 + (bblk[m] | (1 << OPP[d]))] < 0) {
                    return -1;
                }
                blk |= 1 << d;
            }
        }
        for (int pass = 0; pass < 2; ++pass) {
            for (int d = 0; d < 6; ++d) {
                int m = nb[c * 6 + d];
                if (m < 0) {
                    continue;
                }
                if (pass == 0 ? live[m] != s + 1 : !(g[m] == BOOST && bsec[m] == s)) {
                    continue;
                }
                if (BPICK[(1 << d) * 64 + blk] < 0) {
                    continue;
                }
                if (pass == 1 && BPICK[(breq[m] | (1 << OPP[d])) * 64 + bblk[m]] < 0) {
                    continue;
                }
                return d;
            }
        }
        return -1;
    }

    void attach_boosters() {
        std::fill(bsec.begin(), bsec.end(), -1);
        std::fill(bcount.begin(), bcount.end(), 0);
        if (!USE_BOOST) {
            return;
        }
        std::fill(breq.begin(), breq.end(), 0);
        std::fill(bblk.begin(), bblk.end(), 0);
        bool changed = true;
        while (changed) {
            changed = false;
            for (int j = 0; j < (int)orbits.size(); ++j) {
                if (st[j] != BOOST) {
                    continue;
                }
                const Orbit &o = orbits[j];
                if (bsec[o.cells[0]] >= 0) {
                    continue;
                }
                int pick = -1, want = 0;
                for (int s = 0; s < S; ++s) {
                    int blk;
                    int left = need[LAB[o.ks[0]][s]] - bcount[LAB[o.ks[0]][s]];
                    if (left <= want || boost_link(o.cells[0], LAB[o.ks[0]][s], blk) < 0) {
                        continue;
                    }
                    pick = s;
                    want = left;
                }
                if (pick < 0) {
                    continue;
                }
                // every symmetric copy must connect, otherwise the whole orbit is undone
                std::vector<int> done;
                std::vector<std::array<int, 3>> undo;
                bool ok = true;
                for (size_t a = 0; a < o.cells.size(); ++a) {
                    int c = o.cells[a], sa = LAB[o.ks[a]][pick], blk;
                    if (bcount[sa] >= need[sa]) {
                        ok = false;
                        break;
                    }
                    int d = boost_link(c, sa, blk);
                    if (d < 0) {
                        ok = false;
                        break;
                    }
                    int m = nb[c * 6 + d];
                    for (int e = 0; e < 6; ++e) {
                        int x = nb[c * 6 + e];
                        if (x >= 0 && g[x] == BOOST && bsec[x] >= 0 && bsec[x] != sa) {
                            undo.push_back({x, breq[x], bblk[x]});
                            bblk[x] |= 1 << OPP[e];
                        }
                    }
                    bsec[c] = sa;
                    bpar[c] = m;
                    breq[c] = 1 << d;
                    bblk[c] = blk;
                    ++bcount[sa];
                    done.push_back(c);
                    if (g[m] == BOOST) {
                        undo.push_back({m, breq[m], bblk[m]});
                        breq[m] |= 1 << OPP[d];
                    }
                }
                if (ok) {
                    changed = true;
                    continue;
                }
                for (int q = (int)undo.size() - 1; q >= 0; --q) {
                    breq[undo[q][0]] = undo[q][1];
                    bblk[undo[q][0]] = undo[q][2];
                }
                for (int c : done) {
                    --bcount[bsec[c]];
                    bsec[c] = -1;
                    breq[c] = 0;
                    bblk[c] = 0;
                }
            }
        }
    }

    bool boost_met() const {
        for (int s = 0; s < S; ++s) {
            if (bcount[s] != need[s]) {
                return false;
            }
        }
        return true;
    }

    void evaluate() {
        std::fill(comp.begin(), comp.end(), -1);
        for (auto &net : nets) {
            net = Net{};
        }
        int top_start = X * Y * (Z - 1);

        for (int i = 0; i < n; ++i) {
            int v = g[i];
            if (v < 2 || comp[i] >= 0) {
                continue;
            }
            int len = 1, root = -1, required_found = 0;
            bool has = !LOCK;
            queue[0] = i;
            comp[i] = i;
            int head = 0;
            while (head < len) {
                int c = queue[head++];
                if (PATTERN) {
                    if (required_outlet[c] == v - 1) {
                        if (root < 0) {
                            root = c;
                        }
                        ++required_found;
                    }
                } else if (root < 0 && c >= top_start && (!AREA || areaM[c])) {
                    root = c;
                }
                if (!has && cm[c]) {
                    has = true;
                }
                for (int d = 0; d < 6; ++d) {
                    int m = nb[c * 6 + d];
                    if (m >= 0 && comp[m] < 0 && g[m] == v) {
                        comp[m] = i;
                        queue[len++] = m;
                    }
                }
            }
            int slot = v - 2;
            bool outlet_ok = PATTERN ? (required_found == required_count[slot] && required_count[slot] > 0) : (root >= 0);
            if (outlet_ok && has) {
                if (!nets[slot].valid || len > nets[slot].len) {
                    nets[slot] = {true, len, root, i};
                }
            }
        }
        for (int i = 0; i < n; ++i) {
            int v = g[i];
            live[i] = (v > 1 && nets[v - 2].valid && nets[v - 2].id == comp[i]) ? v - 1 : 0;
        }
        attach_boosters();
        if (equal) {
            std::fill(dropped.begin(), dropped.end(), 0);
        }
        std::fill(pts.begin(), pts.end(), 0);
        if (hard) {
            std::fill(owner.begin(), owner.end(), -1);
        }
        // A connector also attaches to compactors. So a compactor touching a live connector belongs
        // to that section only, and one touching two sections' connectors may be used by nobody.
        if (hard) {
            for (int c = 0; c < n; ++c) {
                if (g[c] != 0) {
                    continue;
                }
                for (int d = 0; d < 6; ++d) {
                    int m = nb[c * 6 + d];
                    if (m < 0 || !live[m]) {
                        continue;
                    }
                    int s = live[m] - 1;
                    if (owner[c] < 0) {
                        owner[c] = s;
                    } else if (owner[c] != s) {
                        owner[c] = S;
                        break;
                    }
                }
            }
        }
        for (int j = 0; j < (int)orbits.size(); ++j) {
            choice[j] = -1;
            if (st[j] != 1) {
                continue;
            }
            const Orbit &o = orbits[j];
            masks(o);
            int top = 0, pick = -1, ps = 0;
            bool all = o.allowed.size() == 12, one = all && o.cells.size() == 1;
            int sections[6], ns = 0;
            for (int d = 0; d < 6; ++d) {
                int m = nb[o.cells[0] * 6 + d];
                if (m >= 0 && live[m]) {
                    int l = live[m] - 1;
                    bool exists = false;
                    for (int q = 0; q < ns; ++q) {
                        if (sections[q] == l) {
                            exists = true;
                        }
                    }
                    if (!exists) {
                        sections[ns++] = l;
                    }
                }
            }
            for (int qi = 0; qi < ns; ++qi) {
                int s = sections[qi];
                if (hard) {
                    if (one) {
                        int bad = 0, foreign = 0;
                        for (int d = 0; d < 6; ++d) {
                            if ((compM[0] >> d) & 1) {
                                int m = nb[o.cells[0] * 6 + d], w = owner[m];
                                if (w >= 0 && w != s) {
                                    bad |= 1 << d;
                                }
                            }
                        }
                        for (int t : touched) {
                            if (t != s) {
                                foreign |= conM[t];
                            }
                        }
                        for (int r : o.allowed) {
                            int m = SYS[r];
                            if ((m & bad) != bad || (m & foreign) || !(m & conM[s])) {
                                continue;
                            }
                            int v = CNT[compM[0] & ~m];
                            if (v > top || (v == top && pick >= 0 && pts[s] < pts[ps])) {
                                top = v;
                                pick = r;
                                ps = s;
                            }
                        }
                    } else {
                        for (int r : o.allowed) {
                            int v = hard_gain(o, s, r, false);
                            if (v >= 0 && (v > top || (v == top && pick >= 0 && pts[s] < pts[ps]))) {
                                top = v;
                                pick = r;
                                ps = s;
                            }
                        }
                    }
                    continue;
                }
                if (all) {
                    int r = BEST[conM[s] * 64 + compM[0]];
                    if (r >= 0 && single_route(o, s, r)) {
                        int v = one ? CNT[compM[0] & ~SYS[r]] : gain(o, s, r);
                        if (v > top || (v == top && pick >= 0 && pts[s] < pts[ps])) {
                            top = v;
                            pick = r;
                            ps = s;
                        }
                    } else {
                        // Если оптимальная форма нарушает разделение секций,
                        // проверяем остальные допустимые формы.
                        for (int candidate : o.allowed) {
                            if (!single_route(o, s, candidate)) {
                                continue;
                            }
                            int v = gain(o, s, candidate);
                            if (v > top || (v == top && pick >= 0 && pts[s] < pts[ps])) {
                                top = v;
                                pick = candidate;
                                ps = s;
                            }
                        }
                    }
                } else {
                    for (int r : o.allowed) {
                        if (!single_route(o, s, r)) {
                            continue;
                        }
                        int v = gain(o, s, r);
                        if (v > top || (v == top && pick >= 0 && pts[s] < pts[ps])) {
                            top = v;
                            pick = r;
                            ps = s;
                        }
                    }
                }
            }
            if (pick >= 0) {
                choice[j] = pick;
                sec[j] = ps;
                add(o, ps, pick, 1);
                if (hard) {
                    hard_gain(o, ps, pick, true);
                }
            }
        }
    }

    // which section each used compactor belongs to and how many dispensers touch it
    void count_links() {
        links.assign(n, 0);
        cown.assign(n, -1);
        for (int j = 0; j < (int)orbits.size(); ++j) {
            if (choice[j] < 0) {
                continue;
            }
            const Orbit &o = orbits[j];
            for (int a = 0; a < (int)o.cells.size(); ++a) {
                int k = o.ks[a], r = ROT[k][choice[j]];
                if (r < 0) {
                    continue;
                }
                for (int d = 0; d < 6; ++d) {
                    int m = nb[o.cells[a] * 6 + d];
                    if (m >= 0 && !((SYS[r] >> d) & 1) && g[m] == 0 && !dropped[m]) {
                        ++links[m];
                        cown[m] = LAB[k][sec[j]];
                    }
                }
            }
        }
    }

    // points per section if every section keeps only as many compactors as the poorest one has
    std::vector<int> equal_points() {
        count_links();
        std::vector<std::array<int, 7>> h(S);
        for (auto &a : h) {
            a.fill(0);
        }
        std::vector<int> cnt(S, 0), out(S, 0);
        for (int c = 0; c < n; ++c) {
            if (links[c]) {
                ++h[cown[c]][std::min(links[c], 6)];
                ++cnt[cown[c]];
            }
        }
        int keep = *std::min_element(cnt.begin(), cnt.end());
        for (int s = 0; s < S; ++s) {
            int left = keep;
            for (int v = 6; v > 0 && left > 0; --v) {
                int t = std::min(left, h[s][v]);
                out[s] += t * v;
                left -= t;
            }
        }
        return out;
    }

    void recount_points() {
        std::fill(pts.begin(), pts.end(), 0);
        for (int j = 0; j < (int)orbits.size(); ++j) {
            if (choice[j] >= 0) {
                masks(orbits[j]);
                add(orbits[j], sec[j], choice[j], 1);
            }
        }
    }

    // drop surplus compactors (fewest links first) until counts match, keeping the point tolerance
    bool balance() {
        for (;;) {
            count_links();
            std::vector<int> cnt(S, 0);
            for (int c = 0; c < n; ++c) {
                if (links[c]) {
                    ++cnt[cown[c]];
                }
            }
            int hi = *std::max_element(cnt.begin(), cnt.end()), lo = *std::min_element(cnt.begin(), cnt.end());
            if (hi != lo) {
                int rich = (int)(std::max_element(cnt.begin(), cnt.end()) - cnt.begin()), pick = -1;
                for (int c = 0; c < n; ++c) {
                    if (links[c] && cown[c] == rich && (pick < 0 || links[c] < links[pick])) {
                        pick = c;
                    }
                }
                for (int x : orbits[orbitOf[pick]].cells) {
                    dropped[x] = 1;
                }
                recount_points();
                continue;
            }
            if (*std::max_element(pts.begin(), pts.end()) - *std::min_element(pts.begin(), pts.end()) > tol) {
                std::vector<int> before = pts;
                trim();
                if (pts != before) {
                    continue;
                }
                return false;
            }
            for (int j = 0; j < (int)orbits.size(); ++j) {
                if (choice[j] >= 0) {
                    masks(orbits[j]);
                    if (gain(orbits[j], sec[j], choice[j]) <= 0) {
                        choice[j] = -1;
                    }
                }
            }
            return lo > 0;
        }
    }

    void set_equal(bool on) {
        equal = on && hard && S > 1;
        dropped.assign(n, 0);
        evaluate();
        cur = score().s;
    }

    Score score() {
        std::vector<int> eq;
        if (equal) {
            eq = equal_points();
        }
        const std::vector<int> &v = equal ? eq : pts;
        int lo = *std::min_element(v.begin(), v.end()), c = 0, total = 0;
        for (int p : v) {
            c += std::min(p, lo + tol);
        }
        for (int p : pts) {
            total += p;
        }
        double reward = 0;
        for (int s = 0; s < S; ++s) {
            reward += BOOST_REWARD * bcount[s];
        }
        return {c, lo, c + reward + .001 * total};
    }

    void trim() {
        for (;;) {
            int hi = *std::max_element(pts.begin(), pts.end()), lo = *std::min_element(pts.begin(), pts.end());
            if (hi - lo <= tol) {
                return;
            }
            int rich = (int)(std::max_element(pts.begin(), pts.end()) - pts.begin()), pj = -1, pr = -1;
            int64_t less = 1000000000LL;
            for (int j = 0; j < (int)orbits.size(); ++j) {
                int r0 = choice[j];
                if (r0 < 0) {
                    continue;
                }
                const Orbit &o = orbits[j];
                masks(o);
                for (int q = -1; q < (int)o.allowed.size(); ++q) {
                    int r = (q < 0) ? -1 : o.allowed[q];
                    if (r >= 0 && (gain(o, sec[j], r) < 0 || (hard && !owned_by(o, sec[j], r)))) {
                        continue;
                    }
                    add(o, sec[j], r0, -1);
                    if (r >= 0) {
                        add(o, sec[j], r, 1);
                    }
                    int red = hi - pts[rich];
                    if (r >= 0) {
                        add(o, sec[j], r, -1);
                    }
                    add(o, sec[j], r0, 1);
                    if (red > 0 && red < less) {
                        less = red;
                        pj = j;
                        pr = r;
                    }
                }
            }
            if (pj < 0) {
                return;
            }
            const Orbit &o = orbits[pj];
            masks(o);
            add(o, sec[pj], choice[pj], -1);
            if (pr >= 0) {
                add(o, sec[pj], pr, 1);
            }
            choice[pj] = pr;
        }
    }

    bool tree_for(int label, const std::vector<int> &keep, std::vector<int> *outq = nullptr, std::vector<int> *outfrom = nullptr) const {
        int root = -1, total = 0, top_start = X * Y * (Z - 1);
        for (int i = 0; i < n; ++i) {
            if (PATTERN && required_outlet[i] == label && keep[i] != label) {
                return false;
            }
            if (keep[i] == label) {
                ++total;
                if (root < 0 && (PATTERN ? required_outlet[i] == label : (i >= top_start && (!AREA || areaM[i])))) {
                    root = i;
                }
            }
        }
        std::vector<int> q, from(n, -2);
        if (root >= 0) {
            q.push_back(root);
            from[root] = -1;
        }
        for (size_t h = 0; h < q.size(); ++h) {
            int c = q[h];
            for (int d = 0; d < 6; ++d) {
                int m = nb[c * 6 + d];
                if (m >= 0 && keep[m] == label && from[m] == -2) {
                    from[m] = OPP[d];
                    q.push_back(m);
                }
            }
        }
        if ((int)q.size() != total) {
            return false;
        }
        if (outq) {
            *outq = std::move(q);
        }
        if (outfrom) {
            *outfrom = std::move(from);
        }
        return true;
    }

    bool ok_section(int label, const std::vector<int> &keep, const std::vector<Service> &srv) const {
        for (const auto &s : srv) {
            if (s.section == label) {
                bool connected = false;
                for (int d = 0; d < 6; ++d) {
                    int x = nb[s.cell * 6 + d];
                    if (((s.mask >> d) & 1) && x >= 0 && keep[x] == label) {
                        connected = true;
                        break;
                    }
                }
                if (!connected) {
                    return false;
                }
            }
        }
        return tree_for(label, keep);
    }

    Wiring wire() {
        Wiring w;
        w.type.assign(n, 0);
        w.ori.assign(n, 0);
        w.face.assign(n, 0);
        w.own.assign(n, 0);
        std::vector<int> req(n, 0), blk(n, 0), keep = live;
        std::vector<Service> srv;

        for (int j = 0; j < (int)orbits.size(); ++j) {
            if (choice[j] >= 0) {
                const Orbit &o = orbits[j];
                for (int a = 0; a < (int)o.cells.size(); ++a) {
                    int c = o.cells[a], k = o.ks[a], r = ROT[k][choice[j]];
                    if (r < 0) {
                        return w;
                    }
                    w.type[c] = 1;
                    w.ori[c] = r;
                    srv.push_back({c, LAB[k][sec[j]] + 1, SYS[r]});
                    for (int d = 0; d < 6; ++d) {
                        int m = nb[c * 6 + d];
                        if (m >= 0 && !(SYS[r] >> d & 1) && g[m] == 0 && (!equal || !dropped[m])) {
                            w.type[m] = 3;
                        }
                    }
                }
            }
        }

        std::vector<uint8_t> holds(n, 0);
        for (int c = 0; c < n; ++c) {
            if (bsec[c] >= 0 && g[bpar[c]] != BOOST) {
                holds[bpar[c]] = 1;
            }
        }
        for (const Orbit &o : orbits) {
            if (o.lock || o.required_label >= 0) {
                continue;
            }
            bool used = false;
            for (int c : o.cells) {
                if (holds[c]) {
                    used = true;
                }
            }
            if (used) {
                continue;
            }
            std::vector<int> old;
            old.reserve(o.cells.size());
            bool any = false;
            for (int c : o.cells) {
                old.push_back(keep[c]);
                if (keep[c]) {
                    any = true;
                }
            }
            if (!any) {
                continue;
            }
            for (int c : o.cells) {
                keep[c] = 0;
            }
            bool okay = true;
            for (int l : old) {
                if (l && !ok_section(l, keep, srv)) {
                    okay = false;
                    break;
                }
            }
            // Match the source HTML: keep the removal only when it remains valid;
            // otherwise restore the original compactor cells.
            if (!okay) {
                for (size_t a = 0; a < o.cells.size(); ++a) {
                    keep[o.cells[a]] = old[a];
                }
            }
        }

        const int top_start = X * Y * (Z - 1);
        constexpr int UP_DIR = 4; // DIRS[4] is +Z: from the top layer toward the turret neck.
        for (int l = 1; l <= S; ++l) {
            std::vector<int> q, from;
            if (!tree_for(l, keep, &q, &from) || q.empty()) {
                return w;
            }
            const int outlet_root = q.front();
            if (!PATTERN && outlet_root < top_start) {
                return w;
            }
            // Every section must have at least one top-layer connector whose
            // working face is explicitly open upward in the exported shape.
            if (!PATTERN) {
                req[outlet_root] |= 1 << UP_DIR;
            } else {
                for (int c : q) {
                    if (required_outlet[c] == l) {
                        req[c] |= required_face[c];
                    }
                }
            }
            for (int c : q) {
                int d = from[c];
                if (d >= 0) {
                    req[c] |= 1 << d;
                    req[nb[c * 6 + d]] |= 1 << OPP[d];
                }
            }
        }
        for (const auto &s : srv) {
            for (int d = 0; d < 6; ++d) {
                int x = nb[s.cell * 6 + d];
                if (!((s.mask >> d) & 1) || x < 0 || !keep[x]) {
                    continue;
                }
                // Рабочая грань коннектора не должна смотреть
                // на компактор другой секции.
                if (keep[x] != s.section) {
                    return w;
                }
                req[x] |= 1 << OPP[d];
            }
        }
        for (int c = 0; c < n; ++c) {
            if (bsec[c] >= 0 && g[bpar[c]] != BOOST) {
                for (int d = 0; d < 6; ++d) {
                    if (nb[bpar[c] * 6 + d] == c) {
                        req[bpar[c]] |= 1 << d;
                    }
                }
            }
        }
        for (int c = 0; c < n; ++c) {
            if (keep[c]) {
                for (int d = 0; d < 6; ++d) {
                    int m = nb[c * 6 + d];
                    if (m >= 0 && keep[m] && keep[m] != keep[c]) {
                        blk[c] |= 1 << d;
                    }
                }
            }
        }
        for (const Orbit &o : orbits) {
            if (!keep[o.cells[0]]) {
                continue;
            }
            int r = 0, b = 0;
            for (int a = 0; a < (int)o.cells.size(); ++a) {
                int c = o.cells[a];
                for (int d = 0; d < 6; ++d) {
                    int to = DP[o.ks[a]][d];
                    r |= ((req[c] >> to) & 1) << d;
                    b |= ((blk[c] >> to) & 1) << d;
                }
            }
            int shape = (S > 1) ? PICK[r * 64 + b] : 63;
            if (shape < 0) {
                return w;
            }
            for (int a = 0; a < (int)o.cells.size(); ++a) {
                int c = o.cells[a];
                w.type[c] = 2;
                w.own[c] = keep[c] - 1;
                int mapped = 0;
                for (int d = 0; d < 6; ++d) {
                    int to = DP[o.ks[a]][d];
                    mapped |= ((shape >> d) & 1) << to;
                }
                w.face[c] = mapped;
            }
        }
        for (int c = 0; c < n; ++c) {
            if (bsec[c] >= 0) {
                int shape = BPICK[breq[c] * 64 + bblk[c]];
                if (shape < 0) {
                    return w;
                }
                w.type[c] = 4;
                w.face[c] = shape;
                w.own[c] = bsec[c];
            }
        }
        // Validate the final, post-symmetry connector masks rather than relying
        // only on the requested root direction above. HI[4] is also face 4,
        // so this bit remains the upward face in the exported game rotation.
        std::vector<uint8_t> has_up(S, 0);
        for (int c = top_start; c < n; ++c) {
            if (w.type[c] == 2 && w.own[c] >= 0 && w.own[c] < S && (w.face[c] & (1 << UP_DIR))) {
                has_up[w.own[c]] = 1;
            }
        }
        if (!PATTERN && std::find(has_up.begin(), has_up.end(), uint8_t(0)) != has_up.end()) {
            return w;
        }
        if (PATTERN) {
            for (int c = 0; c < n; ++c) {
                if (required_outlet[c] && (w.type[c] != 2 || (w.face[c] & required_face[c]) != required_face[c])) {
                    return w;
                }
            }
        }
        w.valid = true;
        return w;
    }

    void try_record(Score sc, bool force) {
        if (sc.c <= best_p || !boost_met() || (S > 1 && sc.lo == 0) || (!force && it < skip_until)) {
            return;
        }
        if (equal) {
            if (!balance()) {
                return;
            }
        } else if (S > 1) {
            trim();
        }
        int total = 0;
        for (int p : pts) {
            total += p;
        }
        if (total > best_p && *std::min_element(pts.begin(), pts.end()) > 0) {
            Wiring w = wire();
            if (w.valid) {
                best_p = total;
                best_w = std::move(w);
                best_pts = pts;
                best_boost = bcount;
                if (equal) {
                    count_links();
                    best_cc.assign(S, 0);
                    for (int c = 0; c < n; ++c) {
                        if (links[c]) {
                            ++best_cc[cown[c]];
                        }
                    }
                }
            } else {
                skip_until = it + 25;
            }
        }
    }

    int step(int count) {
        int end = std::min(iters, it + count), N = (int)orbits.size();
        if (PATTERN && mutable_orbits.empty()) {
            evaluate();
            try_record(score(), true);
            it = iters;
            return it;
        }
        while (it < end) {
            double T = std::pow(.15, (double)it / iters);
            int j = PATTERN ? mutable_orbits[rnd((int)mutable_orbits.size())] : rnd(N);
            int h = PATTERN ? mutable_orbits[rnd((int)mutable_orbits.size())] : rnd(N);
            int a = st[j], b = st[h];
            if (rnd01() < .5) {
                put(j, b);
                put(h, a);
            } else {
                int k = rnd(USE_BOOST ? 4 : 3), m = nb[orbits[j].cells[0] * 6 + rnd(6)];
                int value = (k < 2) ? k : k == 3 ? BOOST : 2 + ((m >= 0 && g[m] > 1 && rnd01() < .8) ? g[m] - 2 : rnd(S));
                put(j, value);
            }
            if (st[j] == a && st[h] == b) {
                ++it;
                continue;
            }
            evaluate();
            Score sc = score();
            try_record(sc, false);
            if (sc.s >= cur || rnd01() < std::exp((sc.s - cur) / T)) {
                cur = sc.s;
            } else {
                put(j, a);
                put(h, b);
            }
            ++it;
        }
        if (it >= iters) {
            evaluate();
            try_record(score(), true);
        }
        return it;
    }

    std::string result_json() {
        std::ostringstream o;
        o << "{\"it\":" << it << ",\"best_p\":" << best_p << ",\"has_best\":" << (best_w.valid ? "true" : "false") << ",\"pts\":";
        write_array(o, best_pts);
        o << ",\"cc\":";
        write_array(o, best_cc);
        o << ",\"boost\":";
        write_array(o, best_boost);
        o << ",\"g\":";
        std::vector<int> shown = g;
        for (int &v : shown) {
            if (v == BOOST) {
                v = 0;
            }
        }
        write_array(o, shown);
        std::vector<int> ex(n);
        for (int i = 0; i < n; ++i) {
            ex[i] = exists(i) ? 1 : 0;
        }
        o << ",\"shapeM\":";
        write_array(o, ex);
        o << ",\"outletM\":";
        write_array(o, required_outlet);
        o << ",\"areaM\":";
        write_array(o, areaM);
        o << ",\"nb\":";
        write_array(o, nb);
        o << ",\"type\":";
        write_array(o, best_w.type);
        o << ",\"ori\":";
        write_array(o, best_w.ori);
        o << ",\"face\":";
        write_array(o, best_w.face);
        o << ",\"own\":";
        write_array(o, best_w.own);
        o << "}";
        return o.str();
    }

    template<class V>
    void write_array(std::ostringstream &o, const V &v) {
        o << '[';
        for (size_t i = 0; i < v.size(); ++i) {
            if (i) {
                o << ',';
            }
            o << v[i];
        }
        o << ']';
    }
};

}

// Original entry point: unchanged signature, unchanged behaviour.
CRAM_API void* cram_create(int X, int Y, int Z, int S, int tol, int iters, int sym, int center, int hard, int area, int round_shape,
                           const int* pattern, int pattern_len, const int* boosters, char* err, int errcap) {
    try {
        std::vector<int> p;
        if (pattern_len < 0) {
            throw std::runtime_error("Invalid outlet pattern length.");
        }
        if (pattern_len > 0) {
            if (!pattern) {
                throw std::runtime_error("Missing outlet pattern data.");
            }
            p.assign(pattern, pattern + pattern_len);
        }
        std::vector<int> bo;
        if (boosters && S > 0 && S <= X * Y) {
            bo.assign(boosters, boosters + S);
        }
        return new Engine(X, Y, Z, S, tol, iters, sym, center != 0, hard != 0, area, round_shape != 0, p, bo);
    } catch (const std::exception &e) {
        if (err && errcap > 0) {
            std::strncpy(err, e.what(), errcap - 1);
            err[errcap - 1] = '\0';
        }
        return nullptr;
    } catch (...) {
        if (err && errcap > 0) {
            std::strncpy(err, "Unknown native engine error", errcap - 1);
            err[errcap - 1] = '\0';
        }
        return nullptr;
    }
}

// Extended entry point: adds the optional editor-built shape.
// shape_len == 0 means Square / Circle exactly as before.
CRAM_API void* cram_create_ex(int X, int Y, int Z, int S, int tol, int iters, int sym, int center, int hard, int area, int round_shape,
                              const int* pattern, int pattern_len, const int* boosters, const int* shape, int shape_len, char* err, int errcap) {
    try {
        std::vector<int> p;
        if (pattern_len < 0) {
            throw std::runtime_error("Invalid outlet pattern length.");
        }
        if (pattern_len > 0) {
            if (!pattern) {
                throw std::runtime_error("Missing outlet pattern data.");
            }
            p.assign(pattern, pattern + pattern_len);
        }
        std::vector<int> bo;
        if (boosters && S > 0 && S <= X * Y) {
            bo.assign(boosters, boosters + S);
        }
        std::vector<int> sh;
        if (shape_len < 0) {
            throw std::runtime_error("Invalid editor shape length.");
        }
        if (shape_len > 0) {
            if (!shape) {
                throw std::runtime_error("Missing editor shape data.");
            }
            sh.assign(shape, shape + shape_len);
        }
        return new Engine(X, Y, Z, S, tol, iters, sym, center != 0, hard != 0, area, round_shape != 0, p, bo, sh);
    } catch (const std::exception &e) {
        if (err && errcap > 0) {
            std::strncpy(err, e.what(), errcap - 1);
            err[errcap - 1] = '\0';
        }
        return nullptr;
    } catch (...) {
        if (err && errcap > 0) {
            std::strncpy(err, "Unknown native engine error", errcap - 1);
            err[errcap - 1] = '\0';
        }
        return nullptr;
    }
}

CRAM_API void cram_set_equal(void* p, int on) {
    static_cast<Engine*>(p)->set_equal(on != 0);
}

CRAM_API void cram_free(void* p) {
    delete static_cast<Engine*>(p);
}

CRAM_API int cram_step(void* p, int count) {
    return static_cast<Engine*>(p)->step(count);
}

CRAM_API int cram_get_it(void* p) {
    return static_cast<Engine*>(p)->it;
}

CRAM_API int cram_get_best_p(void* p) {
    return static_cast<Engine*>(p)->best_p;
}

CRAM_API const char* cram_result_json(void* p) {
    static thread_local std::string s;
    s = static_cast<Engine*>(p)->result_json();
    return s.c_str();
}