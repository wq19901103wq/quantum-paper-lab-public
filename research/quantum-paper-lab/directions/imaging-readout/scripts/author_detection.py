"""Author optical simulator / Wei projector adapters and a local weighted PSF fit.

2409.16856 has no complete public GN implementation. The fit below implements
its PSF-plus-global-offset model without the old nonnegative clipping. It keeps
both the literal paper weight and the camera-variance interpretation explicit.
All fitted amplitudes are ADU; multiply by gain (electrons/ADU) for electrons.
"""
import ctypes
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import LinearOperator, cg


def positions(size=1024, grid=40, spacing=20):
    axis = (size - (grid - 1) * spacing) / 2 + spacing * np.arange(grid)
    return tuple(a.ravel() for a in np.meshgrid(axis, axis, indexing='ij'))


def make_simulator(config, exposure_ms, size=1024, grid=40, fill=.55):
    """Reuse the public integration notebook's CMOS camera and optical settings.

    The notebook is a public configuration, not confirmed to be the exact 2024
    paper configuration. Dark-current values come from its config file: passing
    them through CMOSCamera triggers an upstream attribute error in this version.
    """
    from neutral_atom_imaging_simulation import ImageGenerator, Camera, Experiment
    generator = ImageGenerator.ImageGenerator()
    generator.read_config_file(str(config))
    camera = Camera.CMOSCamera(resolution=(size, size), binning=1,
                              physical_pixel_size=4.6, magnification=31.25,
                              exposure_time=exposure_ms / 1000)
    generator.set_camera(camera)
    start = (1 - (grid - 1) * 20 / size) / 2
    experiment = Experiment.TweezerArray(fill_rate=fill, survival_probability=1)
    experiment.configure_atom_sites_camera_space(
        (20 / size, 20 / size), (grid, grid), (start, start), (0, 0))
    generator.set_experiment(experiment)
    # Author code seeds with wall time on its first call. Initialize that guard
    # once, then callers can reseed libc before each frame for resumable runs.
    generator.get_library().randomZeroToOne()
    return generator


def seeded_frame(generator, seed):
    """Fixed libc RNG seed; reproducibility is limited to the same C platform."""
    libc = ctypes.CDLL(None)
    libc.srand.argtypes = [ctypes.c_uint]
    libc.srand(ctypes.c_uint(seed))
    image, truth = generator.create_image(approximation_steps=1)
    return image, truth.astype(bool)


def psf_design(psf, shape, ys, xs):
    """Sparse shifted PSFs. Reject edge clipping instead of renormalizing it."""
    psf = np.asarray(psf, dtype=float)
    if psf.ndim != 2 or any(v % 2 != 1 for v in psf.shape):
        raise ValueError('PSF must have odd dimensions')
    if not np.isfinite(psf).all() or psf.sum() <= 0:
        raise ValueError('invalid PSF')
    psf = psf / psf.sum()
    dy, dx = np.indices(psf.shape)
    iy = np.asarray(ys, int)[:, None] + (dy - psf.shape[0] // 2).ravel()
    ix = np.asarray(xs, int)[:, None] + (dx - psf.shape[1] // 2).ravel()
    if np.any(iy < 0) or np.any(ix < 0) or np.any(iy >= shape[0]) or np.any(ix >= shape[1]):
        raise ValueError('PSF extends outside image')
    pixels = (iy * shape[1] + ix).ravel()
    sites = np.repeat(np.arange(len(ys)), psf.size)
    return sparse.csc_matrix((np.tile(psf.ravel(), len(ys)), (pixels, sites)),
                             shape=(int(np.prod(shape)), len(ys)))


class WeightedPSFFit:
    """Global PSF fit with a single offset, using Schur-complement CG.

    Eliminating the offset avoids materializing an all-ones image column or a
    dense site×site matrix. Each weighted linear solve is exact to CG tolerance;
    IRLS updates noise weights between solves. No truth labels enter this fit.
    """
    def __init__(self, psf, shape, ys, xs, gain=.11, read_sigma=4.):
        if gain <= 0 or read_sigma <= 0:
            raise ValueError('gain and read_sigma must be positive')
        self.a = psf_design(psf, shape, ys, xs)
        self.shape, self.gain, self.sigma = tuple(shape), gain, read_sigma

    def fit(self, image, variance='paper', iterations=8, tolerance=1e-7):
        if variance not in ('paper', 'camera'):
            raise ValueError('variance must be paper or camera')
        image = np.asarray(image, float)
        if image.shape != self.shape or not np.isfinite(image).all():
            raise ValueError('invalid image')
        a, y = self.a, image.ravel()
        bias = float(np.median(y))
        gamma = np.zeros(a.shape[1])
        trace = []
        for iteration in range(iterations):
            signal = a @ gamma
            model = signal + bias
            # Paper IV.E states sigma²+c. The camera chain instead implies
            # sigma²+(c-o)/g. Compare both instead of hiding this ambiguity.
            shot = np.maximum(model if variance == 'paper' else signal / self.gain, 0)
            w = 1 / (self.sigma ** 2 + shot)
            weighted = a.multiply(w[:, None]).tocsc()
            normal = (a.T @ weighted).tocsr()
            s, sw = np.asarray(a.T @ w).ravel(), float(w.sum())
            wy = w * y
            rhs = np.asarray(a.T @ wy).ravel() - s * (wy.sum() / sw)
            operator = LinearOperator(normal.shape,
                matvec=lambda v: normal @ v - s * (s @ v / sw), dtype=float)
            diagonal = normal.diagonal() - s * s / sw
            preconditioner = LinearOperator(normal.shape, matvec=lambda v: v / diagonal,
                                             dtype=float)
            fitted, info = cg(operator, rhs, x0=gamma, M=preconditioner,
                              rtol=tolerance, atol=0., maxiter=1000)
            if info != 0:
                raise RuntimeError(f'CG did not converge: info={info}')
            new_bias = float((wy.sum() - s @ fitted) / sw)
            change = float(np.linalg.norm(fitted - gamma) / max(np.linalg.norm(fitted), 1.))
            gamma, bias = fitted, new_bias
            residual = y - a @ gamma - bias
            trace.append(dict(iteration=iteration + 1, offset_adu=bias,
                              relative_change=change,
                              weighted_mse=float(np.mean(w * residual ** 2))))
            if iteration > 0 and change < tolerance:
                break
        return gamma, trace


class StateReconstruction:
    """Original Wei library, known lattice phase (NPR in the paper)."""
    def __init__(self, psf, ys, xs, spacing=20, projector_size=61):
        import numba
        import state_reconstruction as srec
        from libics.tools.trafo.linear import AffineTrafo2d
        numba.set_num_threads(1)
        self.ys, self.xs = ys, xs
        trafo = AffineTrafo2d()
        trafo.set_origin_axes(magnification=[spacing, spacing], angle=[0, 0])
        trafo.set_offset_by_point_pair([0, 0], [float(ys[0]), float(xs[0])])
        ipsf = srec.IntegratedPsfGenerator(psf=psf, psf_supersample=1)
        self.projector = srec.ProjectorGenerator(trafo_site_to_image=trafo,
            integrated_psf_generator=ipsf, proj_shape=(projector_size, projector_size))
        self.projector.setup_cache(from_file=False, to_file=False)

    def scores(self, image):
        from state_reconstruction.est.proj_est import get_local_images, apply_projectors
        local = get_local_images(self.ys, self.xs, image,
                                 shape=self.projector.proj_shape, psf_supersample=1)
        return apply_projectors(local, self.projector)
