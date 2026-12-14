/* d(loss)/d(waiting time) for the raw Gaussian counts before normalization. */
#include <math.h>

void input_gradient(const float *x, const float *centers, const float *grad_counts,
                    int rows, int intervals, int bins, float sigma, float *grad_x) {
    const float spacing = (centers[bins-1] - centers[0]) / (bins-1);
    for (int i = 0; i < rows; i++) {
        for (int j = 0; j < intervals; j++) {
            float value = x[i*intervals+j];
            /* Beyond 15 sigma even the unweighted exponential underflows in float32. */
            int first = fmaxf(0, floorf((value-centers[0]-15*sigma)/spacing));
            int last = fminf(bins-1, ceilf((value-centers[0]+15*sigma)/spacing));
            float sum = 0;
            for (int k = first; k <= last; k++) {
                float dx = value - centers[k];
                float w = expf(-(dx*dx)/(2*sigma*sigma));
                sum -= (grad_counts[i*bins+k]*w)/(sigma*sigma)*dx;
            }
            grad_x[i*intervals+j] = sum;
        }
    }
}
