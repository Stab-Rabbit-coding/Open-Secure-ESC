// Negotiated-congestion grid router for the 6S / 10 A brushed controller board.
//
// Reads the problem that build_layout.py writes, routes on F.Cu and B.Cu only, and lets a
// GND / 3V3 / VBAT / VMOT pad finish at any legal via into its inner plane.  Track-to-track
// conflicts are priced up each pass until none is left (PathFinder method, McMurchie and
// Ebeling 1995, named from memory; not a cited requirement).
//
// Authored by Claude (Anthropic) 2026-12-28.  AI-generated; not human-authored.
//
// Build:  g++ -O3 -o router router.cpp       Run:  router problem.txt routes.txt [passes] [seed]
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <queue>
#include <random>
#include <string>
#include <vector>
using namespace std;

const double G = 0.1;  // grid, mm
int NX, NY, NC;
struct Net { string name; double hw, clr, tclr; int plane; bool iso; int hv; };  // plane: -1 none, else code
struct Pad { int net; double x0, y0, x1, y1; };
struct Fix { int net, layer; double x0, y0, x1, y1, hw; };  // layer -1 = both
struct Conn { int net; vector<int> pads; bool toPlane; };
vector<Net> nets; vector<Pad> pads; vector<Fix> fixes; vector<Conn> conns;
struct Area { double x0, y0, x1, y1; };
vector<Area> areas;     // no tracks on the part face (footprint rule areas)
vector<signed char> planeAt;  // In2 plane code per cell
double viaHw, logicX, viaX, isoX, edge, W, L;
const double HV_CLR = 0.405;

double boxGap(double x, double y, double a, double b, double c, double d) {
  return hypot(max({a - x, x - c, 0.0}), max({b - y, y - d, 0.0}));
}
double segGap(double x, double y, const Fix& f) {
  double dx = f.x1 - f.x0, dy = f.y1 - f.y0, q = dx * dx + dy * dy;
  double t = q > 0 ? ((x - f.x0) * dx + (y - f.y0) * dy) / q : 0;
  t = max(0.0, min(1.0, t));
  return hypot(f.x0 + t * dx - x, f.y0 + t * dy - y);
}
int cell(int i, int j, int l) { return l * NX * NY + j * NX + i; }

// Radius classes: track half-widths in use, plus the via.
vector<double> rad; vector<int> rhv;  // hv: supply nets that keep 0.4 mm from each other
int rc(double hw, int hv) {
  for (size_t k = 0; k < rad.size(); k++) if (fabs(rad[k] - hw) < 1e-6 && rhv[k] == hv) return k;
  rad.push_back(hw); rhv.push_back(hv); return rad.size() - 1;
}
vector<vector<short>> occ;  // per class, per cell: how many nets are too close
struct Route { vector<pair<int, double>> pts; vector<array<int, 3>> segs; vector<int> vias; };
vector<vector<Route>> cur;              // per net, its routes
vector<vector<vector<int>>> stamped;    // per net, per class: cells counted

void stamp(int n) {
  static vector<int> mark; static int tick = 0;
  if (mark.empty()) mark.assign(NC, 0);
  for (size_t k = 0; k < rad.size(); k++) {
    auto& S = stamped[n][k];
    for (int c : S) occ[k][c]--;
    S.clear(); tick++;
    for (auto& r : cur[n]) for (auto& p : r.pts) {
      double R = p.second + (nets[n].hv && rhv[k] ? HV_CLR : nets[n].tclr) + rad[k] - 1e-6;
      int m = ceil(R / G), l = p.first / (NX * NY), q = p.first % (NX * NY), i = q % NX, j = q / NX;
      for (int b = max(0, j - m); b <= min(NY - 1, j + m); b++)
        for (int a = max(0, i - m); a <= min(NX - 1, i + m); a++)
          if (hypot(a - i, b - j) * G < R) {
            int c = cell(a, b, l);
            if (mark[c] != tick) { mark[c] = tick; S.push_back(c); occ[k][c]++; }
          }
    }
  }
}

// Cells a net may use, for tracks and for vias.
void legal(int n, vector<char>& T, vector<char>& V) {
  T.assign(NC, 1); V.assign(size_t(NX) * NY, 1);
  double hw = nets[n].hw;
  for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
    double x = i * G, y = j * G; bool t = true, v = true;
    double lo = nets[n].iso ? isoX : edge, hi = nets[n].iso ? L - edge : logicX;
    if (x < lo + hw || x > hi - hw || y < edge + hw || y > W - edge - hw) t = false;
    double vh = nets[n].iso ? L - edge - viaHw : viaX;
    if (x < lo + viaHw || x > vh || y < edge + viaHw || y > W - edge - viaHw) v = false;
    bool face = t;
    for (auto& a : areas) if (boxGap(x, y, a.x0, a.y0, a.x1, a.y1) < hw + 0.01) face = false;
    for (auto& a : areas) if (boxGap(x, y, a.x0, a.y0, a.x1, a.y1) < viaHw + 0.01) v = false;
    if (!face) T[cell(i, j, 0)] = 0;
    if (!t) T[cell(i, j, 0)] = T[cell(i, j, 1)] = 0;
    if (!v) V[j * NX + i] = 0;
  }
  auto sweep = [&](double x0, double y0, double x1, double y1, double far, auto gap, bool own, int layer) {
    int a0 = max(0, (int)floor((x0 - far) / G)), a1 = min(NX - 1, (int)ceil((x1 + far) / G));
    int b0 = max(0, (int)floor((y0 - far) / G)), b1 = min(NY - 1, (int)ceil((y1 + far) / G));
    for (int j = b0; j <= b1; j++) for (int i = a0; i <= a1; i++) {
      double g = gap(i * G, j * G);
      if (own) { if (g < viaHw + 0.03) V[j * NX + i] = 0; continue; }
      if (g < viaHw + far - 1.0) V[j * NX + i] = 0;
      if (g < hw + far - 1.0) for (int l = 0; l < 2; l++) if (layer < 0 || layer == l) T[cell(i, j, l)] = 0;
    }
  };
  for (auto& p : pads) {
    double c = p.net >= 0 ? max(nets[n].clr, nets[p.net].clr) : nets[n].clr;
    auto g = [&](double x, double y) { return boxGap(x, y, p.x0, p.y0, p.x1, p.y1); };
    sweep(p.x0, p.y0, p.x1, p.y1, c + 1.0, g, p.net == n, 0);
  }
  for (auto& f : fixes) {
    if (f.net == n) {
      if (f.layer < 0)  // another via of this net: keep the holes apart
        sweep(f.x0, f.y0, f.x1, f.y1, 1.0, [&](double x, double y) { return segGap(x, y, f) - viaHw; }, true, -1);
      continue;
    }
    auto g = [&](double x, double y) { return segGap(x, y, f) - f.hw; };
    sweep(min(f.x0, f.x1), min(f.y0, f.y1), max(f.x0, f.x1), max(f.y0, f.y1),
          (nets[n].hv && nets[f.net].hv ? HV_CLR : max({nets[n].clr, nets[f.net].clr, nets[n].tclr, nets[f.net].tclr})) + 1.0,
          g, false, f.layer);
  }
}

int main(int argc, char** argv) {
  ifstream f(argv[1]); int passes = argc > 3 ? atoi(argv[3]) : 60;
  f >> L >> W >> edge >> logicX >> viaX >> isoX >> viaHw;
  NX = round(L / G) + 1; NY = round(W / G) + 1; NC = 2 * NX * NY;
  int n; f >> n; nets.resize(n);
  for (auto& q : nets) { double w; f >> q.name >> w >> q.clr >> q.tclr >> q.plane >> q.iso >> q.hv; q.hw = w / 2; }
  f >> n; pads.resize(n); for (auto& p : pads) f >> p.net >> p.x0 >> p.y0 >> p.x1 >> p.y1;
  f >> n; fixes.resize(n); for (auto& p : fixes) f >> p.net >> p.layer >> p.x0 >> p.y0 >> p.x1 >> p.y1 >> p.hw;
  planeAt.assign(size_t(NX) * NY, 0);
  for (int j = 0; j < NY; j++) { string s; f >> s; for (int i = 0; i < NX; i++) planeAt[j * NX + i] = s[i] - '0'; }
  f >> n; areas.resize(n); for (auto& a : areas) f >> a.x0 >> a.y0 >> a.x1 >> a.y1;
  f >> n; conns.resize(n);
  for (auto& c : conns) { int k; f >> c.net >> c.toPlane >> k; c.pads.resize(k); for (int& p : c.pads) f >> p; }
  for (auto& q : nets) { rc(q.hw, q.hv); rc(viaHw, q.hv); }
  occ.assign(rad.size(), vector<short>(NC, 0));
  cur.resize(nets.size()); stamped.assign(nets.size(), vector<vector<int>>(rad.size()));
  vector<vector<char>> T(nets.size()), V(nets.size());
  for (size_t i = 0; i < nets.size(); i++) legal(i, T[i], V[i]);
  vector<vector<int>> byNet(nets.size());
  for (size_t c = 0; c < conns.size(); c++) byNet[conns[c].net].push_back(c);
  vector<float> hist(NC, 0), dist(NC); vector<int> from(NC), seen(NC, 0); int tick = 0;
  vector<int> order; for (size_t i = 0; i < nets.size(); i++) if (byNet[i].size()) order.push_back(i);
  mt19937 rng(argc > 4 ? atoi(argv[4]) : 1);  // net order; a new seed gives another route
  double pf = 0.6; int best = 1 << 30; vector<vector<Route>> keep; vector<string> fails;
  auto padCells = [&](int p, int net) {
    vector<int> out; auto& q = pads[p]; double hw = nets[net].hw;
    double sx = min((q.x1 - q.x0) / 2 - 1e-6, hw), sy = min((q.y1 - q.y0) / 2 - 1e-6, hw);
    for (int j = ceil((q.y0 + sy) / G - 0.5); j <= floor((q.y1 - sy) / G + 0.5); j++)
      for (int i = ceil((q.x0 + sx) / G - 0.5); i <= floor((q.x1 - sx) / G + 0.5); i++)
        if (T[net][cell(i, j, 0)]) out.push_back(cell(i, j, 0));
    return out;
  };
  // plane pads that already have their vias: a small pad may join one instead of dropping a via
  vector<vector<int>> grounded(nets.size()); vector<char> inConn(pads.size(), 0);
  for (auto& c : conns) if (c.toPlane) for (int p : c.pads) inConn[p] = 1;
  for (size_t p = 0; p < pads.size(); p++) if (pads[p].net >= 0 && nets[pads[p].net].plane >= 0 && !inConn[p]) grounded[pads[p].net].push_back(p);
  vector<char> dirty(nets.size(), 1);
  for (int pass = 1; pass <= passes; pass++) {
    shuffle(order.begin(), order.end(), rng);
    stable_sort(order.begin(), order.end(), [&](int a, int b) { return (nets[a].plane >= 0) < (nets[b].plane >= 0); });
    fails.clear();
    for (int net : order) {
      if (pass > 12 && pass % 12 && !dirty[net]) continue;
      cur[net].clear(); stamp(net);
      int k = rc(nets[net].hw, nets[net].hv), kv = rc(viaHw, nets[net].hv); vector<char>&t = T[net], &v = V[net];
      vector<int> ownVias;
      for (int ci : byNet[net]) {
        Conn& c = conns[ci]; vector<int> tree;
        vector<char> done(c.pads.size(), 0);
        done[0] = 1; tree = padCells(c.pads[0], net);
        int left = c.pads.size() - 1;
        if (c.toPlane) for (size_t a = 1; a < c.pads.size(); a++) for (int q : padCells(c.pads[a], net)) tree.push_back(q);
        if (c.toPlane) left = 1;
        while (left > 0) {
          static vector<int> goal; if (goal.empty()) goal.assign(NC, -1);
          vector<int> set;
          if (!c.toPlane) for (size_t a = 0; a < c.pads.size(); a++) if (!done[a])
            for (int q : padCells(c.pads[a], net)) { goal[q] = a; set.push_back(q); }
          if (c.toPlane) for (int p : grounded[net]) for (int q : padCells(p, net)) { goal[q] = 9999; set.push_back(q); }
          tick++; priority_queue<pair<float, int>, vector<pair<float, int>>, greater<>> Q;
          for (int q : tree) { dist[q] = 0; seen[q] = tick; from[q] = -1; Q.push({0, q}); }
          int end = -1; bool endVia = false;
          while (!Q.empty()) {
            auto [d, u] = Q.top(); Q.pop();
            if (u < 0) { end = -u - 1; endVia = true; break; }
            if (d > dist[u] + 1e-5) continue;
            if (goal[u] >= 0) { end = u; break; }
            int l = u / (NX * NY), q = u % (NX * NY), i = q % NX, j = q / NX;
            auto viaCost = [&]() {
              int o = occ[kv][cell(i, j, 0)] + occ[kv][cell(i, j, 1)];
              return 8.0 * (1 + hist[cell(i, j, 0)] + hist[cell(i, j, 1)]) * (1 + pf * o * 3);
            };
            bool viaOk = v[q];
            for (int w : ownVias) if (viaOk && hypot(w % NX - i, w / NX - j) * G < 2 * viaHw + 0.25) viaOk = false;
            if (c.toPlane && viaOk && (nets[net].plane == 9 || (planeAt[q] == nets[net].plane)))
              Q.push({(float)(d + viaCost() * 0.6), -u - 1});
            auto go = [&](int w, double cost) {
              float nd = d + cost;
              if (seen[w] != tick || nd < dist[w] - 1e-5) { seen[w] = tick; dist[w] = nd; from[w] = u; Q.push({nd, w}); }
            };
            for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) {
              if (!a && !b) continue; int x = i + a, y = j + b;
              if (x < 0 || y < 0 || x >= NX || y >= NY) continue; int w = cell(x, y, l);
              if (!t[w]) continue;
              go(w, (a && b ? 1.4142 : 1.0) * (1 + hist[w]) * (1 + pf * occ[k][w]));
            }
            int w = cell(i, j, 1 - l);
            if (viaOk && t[w]) go(w, viaCost());
          }
          for (int q : set) goal[q] = -1;
          if (end < 0) { fails.push_back(nets[net].name + ":" + to_string(c.pads[0])); break; }
          Route r; int hit = -1;
          if (!c.toPlane) { auto& pp = c.pads; for (size_t a = 0; a < pp.size(); a++) if (!done[a]) for (int q : padCells(pp[a], net)) if (q == end) hit = a; }
          if (endVia) { r.vias.push_back(end % (NX * NY)); }
          for (int u = end; u >= 0; u = from[u]) {
            r.pts.push_back({u, nets[net].hw}); tree.push_back(u);
            if (from[u] >= 0) {
              if (u / (NX * NY) != from[u] / (NX * NY)) r.vias.push_back(u % (NX * NY));
              else r.segs.push_back({u, from[u], 0});
            }
          }
          for (int q : r.vias) { ownVias.push_back(q); r.pts.push_back({q, viaHw}); r.pts.push_back({q + NX * NY, viaHw}); }
          cur[net].push_back(r);
          if (c.toPlane) left = 0; else { done[hit] = 1; left--; for (int q : padCells(c.pads[hit], net)) tree.push_back(q); }
        }
      }
      stamp(net);
    }
    // conflicts: a net's own copper cell counted by another net
    int bad = 0;
    for (int net : order) dirty[net] = 0;
    for (auto& s : fails) for (int net : order) if (s.rfind(nets[net].name + ":", 0) == 0) dirty[net] = 1;
    for (int net : order) for (auto& r : cur[net]) for (auto& p : r.pts) {
      int k = rc(p.second, nets[net].hv);
      if (occ[k][p.first] > 1) { bad++; dirty[net] = 1; hist[p.first] += 0.8; }
    }
    int score = bad + 1000 * fails.size();
    if (score < best) { best = score; keep = cur; }
    if (pass % 10 == 0 || score == 0) { fprintf(stderr, "pass %d conflicts %d no path %zu:", pass, bad, fails.size()); for (auto& s : fails) fprintf(stderr, " %s", s.c_str()); fprintf(stderr, "\n"); }
    if (score == 0) break;
    pf = min(pf * 1.25, 60.0);
  }
  ofstream o(argv[2]);
  for (size_t net = 0; net < nets.size(); net++) for (auto& r : keep[net]) {
    for (int q : r.vias) o << "V " << nets[net].name << " " << (q % NX) * G << " " << (q / NX) * G << "\n";
    // join runs that keep one direction on one layer
    size_t k = 0;
    while (k < r.segs.size()) {
      int a = r.segs[k][0], b = r.segs[k][1], step = b - a; k++;
      while (k < r.segs.size() && r.segs[k][0] == b && r.segs[k][1] - b == step) b = r.segs[k++][1];
      int l = a / (NX * NY); a %= NX * NY; b %= NX * NY;
      o << "T " << nets[net].name << " " << l << " " << nets[net].hw * 2 << " " << (a % NX) * G << " " << (a / NX) * G << " " << (b % NX) * G << " " << (b / NX) * G << "\n";
    }
  }
  // where conflicts remain
  cur = keep;
  for (size_t net = 0; net < nets.size(); net++) stamp(net);
  for (size_t net = 0; net < nets.size(); net++) for (auto& r : keep[net]) {
    int m = 0, at = 0;
    for (auto& p : r.pts) if (occ[rc(p.second, nets[net].hv)][p.first] > 1) { m++; at = p.first; }
    if (m) fprintf(stderr, "  conflict %s: %d cells near %.1f %.1f layer %d\n", nets[net].name.c_str(), m,
                   at % (NX * NY) % NX * G, at % (NX * NY) / NX * G, at / (NX * NY));
  }
  fprintf(stderr, "best score %d (0 = every connection made, no conflict)\n", best);
  return best ? 1 : 0;
}
