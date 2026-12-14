/* Raw Gaussian counts and their derivative with respect to log(sigma).
   All fixed centers inside 13 standard deviations are included. */
#include <math.h>
#include <stddef.h>

void histogram(const float *x, const float *centers, int rows, int intervals,
               int bins, float sigma, float *counts, float *deriv) {
    const float spacing = (centers[bins-1] - centers[0]) / (bins-1);
    for (int i = 0; i < rows; ++i) {
        float *out = counts + i*bins;
        float *grad = deriv ? deriv + i*bins : NULL;
        for (int j = 0; j < intervals; ++j) {
            float value = x[i*intervals+j];
            int first = fmaxf(0, floorf((value-centers[0]-13*sigma)/spacing));
            int last = fminf(bins-1, ceilf((value-centers[0]+13*sigma)/spacing));
            for (int k = first; k <= last; ++k) {
                float u = (value-centers[k])/sigma;
                float w = expf(-0.5f*u*u);
                out[k] += w;
                if (grad) grad[k] += w*u*u;
            }
        }
    }
}
