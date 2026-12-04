"""Wei's image-derived lattice phase, sharing the existing NPR projector.

The author optimizer sees only the image. Occupancies are never supplied.
PSF, projector crop, integer-pixel phase resolution and thresholds remain the
same as the saved NPR comparison; this adds only the phase-estimation branch.
"""
import numpy as np

from author_detection import StateReconstruction


class PhaseStateReconstruction(StateReconstruction):
    def scores_at_phase(self, image, phase):
        from state_reconstruction.est.proj_est import get_local_images, apply_projectors
        from state_reconstruction.gen.trafo_gen import get_trafo_site_to_image

        original = self.projector.trafo_site_to_image
        reference = np.array([self.ys[0], self.xs[0]], dtype=float)
        trafo = get_trafo_site_to_image(original, phase=np.asarray(phase),
                                      phase_ref_image=reference,
                                      phase_ref_site=np.zeros(2))
        sites = original.coord_to_origin(np.column_stack((self.ys, self.xs)))
        coords = trafo.coord_to_target(sites)
        local = get_local_images(coords[:, 0], coords[:, 1], image,
                                 shape=self.projector.proj_shape,
                                 psf_supersample=self.projector.psf_supersample)
        values = apply_projectors(local, self.projector)
        return values, coords[0] - reference

    def estimate_scores(self, image):
        from state_reconstruction.est.trafo_est import get_trafo_phase_from_projections

        phase = get_trafo_phase_from_projections(
            image, self.projector,
            phase_ref_image=np.array([self.ys[0], self.xs[0]], dtype=float),
            phase_ref_site=np.zeros(2), search_range=1)
        values, shift = self.scores_at_phase(image, phase)
        return values, dict(phase_lattice_units=phase.tolist(),
                           shift_pixels=shift.tolist())
