// Shallow-ice model on a square grid. Explicit diffusion with adaptive step. Fields: bed (m), ice h (m).
// mass balance: b = min(bmax, grad*(s - ELA(x,y))) with a little aspect/shade term given per cell.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
int main(int c, char **v) { // ice nx nz dx bed.f32 ela.f32 out.f32 grad_abl grad_acc bmax years
  int nx = atoi(v[1]), nz = atoi(v[2]); double dx = atof(v[3]); size_t n = (size_t)nx * nz; float *b = malloc(4 * n), *E = malloc(4 * n); double *h = calloc(n, 8), *D = calloc(n, 8), *q = calloc(n, 8);
  FILE *f = fopen(v[4], "rb"); fread(b, 4, n, f); fclose(f); f = fopen(v[5], "rb"); fread(E, 4, n, f); fclose(f); double ga = atof(v[7]), gc = atof(v[8]), bm = atof(v[9]), T = atof(v[10]); if (c > 11) { f = fopen(v[11], "rb"); float *t0 = malloc(4 * n); if (f) { fread(t0, 4, n, f); fclose(f); for (size_t a = 0; a < n; a++) h[a] = t0[a]; } }
  double A = 2.4e-24 * 31556926., rg = 917 * 9.81, G = 2 * A * pow(rg, 3) / 5, fs = 5.7e-20 * 31556926. * pow(rg, 3) * .6; double t = 0; long k = 0; // Glen n=3 deformation and Budd-like sliding
  while (t < T) {
    double dm = 1e-9;
    for (int j = 0; j < nz - 1; j++) for (int i = 0; i < nx - 1; i++) { size_t a = (size_t)j * nx + i; double H = .25 * (h[a] + h[a + 1] + h[a + nx] + h[a + nx + 1]); if (H < .5) { D[a] = 0; continue; }
      double s0 = b[a] + h[a], s1 = b[a + 1] + h[a + 1], s2 = b[a + nx] + h[a + nx], s3 = b[a + nx + 1] + h[a + nx + 1], sx = (s1 + s3 - s0 - s2) / (2 * dx), sy = (s2 + s3 - s0 - s1) / (2 * dx), g2 = sx * sx + sy * sy; if (g2 > .16) g2 = .16; D[a] = (G * pow(H, 5) + fs * pow(H, 3)) * g2; if (D[a] > dm) dm = D[a]; }
    double dt = .2 * dx * dx / dm; if (dt > .5) dt = .5; if (t + dt > T) dt = T - t + 1e-9;
    memset(q, 0, 8 * n);
    for (int j = 1; j < nz - 1; j++) for (int i = 1; i < nx - 1; i++) { size_t a = (size_t)j * nx + i; double s = b[a] + h[a];
      double de = .5 * (D[a] + D[a - nx]), ds = .5 * (D[a] + D[a - 1]), fe = de * (b[a + 1] + h[a + 1] - s) / dx, fsn = ds * (b[a + nx] + h[a + nx] - s) / dx;
      if (h[a] <= 0 && fe < 0) fe = 0; if (h[a + 1] <= 0 && fe > 0) fe = 0; if (h[a] <= 0 && fsn < 0) fsn = 0; if (h[a + nx] <= 0 && fsn > 0) fsn = 0; q[a] += fe / dx; q[a + 1] -= fe / dx; q[a] += fsn / dx; q[a + nx] -= fsn / dx; }
    for (size_t a = 0; a < n; a++) { double z = b[a] + h[a] - E[a], m = z > 0 ? fmin(bm, gc * z) : ga * z; h[a] += dt * (q[a] + (h[a] > 0 || m > 0 ? m : 0)); if (h[a] < 0) h[a] = 0; }
    t += dt; if (++k % 4000 == 0) { double V = 0, X = 0, ar = 0; for (size_t a = 0; a < n; a++) { V += h[a]; if (h[a] > X) X = h[a]; ar += h[a] > 5; } fprintf(stderr, "t %.0f dt %.4f vol %.2f km3 area %.0f km2 max %.0f m\n", t, dt, V * dx * dx / 1e9, ar * dx * dx / 1e6, X); } }
  float *o = malloc(4 * n); for (size_t a = 0; a < n; a++) o[a] = h[a]; f = fopen(v[6], "wb"); fwrite(o, 4, n, f); fclose(f); return 0; }
