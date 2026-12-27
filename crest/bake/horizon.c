// Skyline angle toward each azimuth, for every cell. in: f32 heights (nz*nx), cell size m. out: u8 per azimuth (angle*4 deg), plus sky openness (f32 0..1)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <pthread.h>
static int nx, nz, NA; static float dx, *h, *open_; static unsigned char *out; static float hmax; static double az0, daz; static int NS;
static inline float at(float x, float y) { int i = (int)x, j = (int)y; float f = x - i, g = y - j; const float *p = h + (size_t)j * nx + i; return (p[0] * (1 - f) + p[1] * f) * (1 - g) + (p[nx] * (1 - f) + p[nx + 1] * f) * g; }
static void *work(void *a) { long k0 = (long)a; for (int j = k0; j < nz; j += 2) for (int i = 0; i < nx; i++) { float z = h[(size_t)j * nx + i]; float so = 0; for (int s = 0; s < NA + NS; s++) { int main_ = s < NA; double A = main_ ? (az0 + daz * s) : (360. * (s - NA) / NS); float ux = sin(A * M_PI / 180), uy = -cos(A * M_PI / 180), t = 0; float d = 1.f, lim = main_ ? 26000.f : 3500.f;
      while (d * dx < lim) { float x = i + ux * d, y = j + uy * d; if (x < 0 || y < 0 || x >= nx - 1 || y >= nz - 1) break; float v = (at(x, y) - z) / (d * dx); if (v > t) t = v; if ((hmax - z) / (d * dx) < t) break; d += .6f + d * .035f; }
      if (main_) { float g = atanf(t) * 57.29578f * 4; out[((size_t)s * nz + j) * nx + i] = g > 255 ? 255 : (unsigned char)(g + .5f); } else so += 1.f / (1.f + t * t); }
    if (NS) open_[(size_t)j * nx + i] = so / NS; } return 0; }
int main(int c, char **v) { nx = atoi(v[1]); nz = atoi(v[2]); dx = atof(v[3]); NA = atoi(v[7]); az0 = atof(v[8]); daz = atof(v[9]); NS = atoi(v[10]); size_t n = (size_t)nx * nz; h = malloc(4 * n); out = malloc(n * (NA ? NA : 1)); open_ = calloc(n, 4); FILE *f = fopen(v[4], "rb"); if (fread(h, 4, n, f) != n) return 2; fclose(f); hmax = 0; for (size_t i = 0; i < n; i++) if (h[i] > hmax) hmax = h[i];
  pthread_t t[2]; for (long k = 0; k < 2; k++) pthread_create(t + k, 0, work, (void *)k); for (int k = 0; k < 2; k++) pthread_join(t[k], 0); f = fopen(v[5], "wb"); fwrite(out, 1, n * NA, f); fclose(f); f = fopen(v[6], "wb"); fwrite(open_, 4, n, f); fclose(f); return 0; }
