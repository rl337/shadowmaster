import numpy as np
import pytest

from shadowmaster.errors import PlanError
from shadowmaster.model.figure import BUILTIN_FIGURES, figure_from_spec
from shadowmaster.noise import SeededNoise
from shadowmaster.render.raster import RasterRenderer, RenderProfile
from shadowmaster.stage import Stage

BANDS = {"D0": 0.0, "D2": 45.0}


def rigged(back: str, radius_cm: float = 2.0) -> Stage:
    stage = Stage(300, BANDS, SeededNoise())
    stage.rig_light("K", "electric", position_cm=[0, 0, 300], radius_cm=radius_cm, back=back,
                    reflector_radius_cm=15, bands=["D0", "D2"])
    stage.place_prop("p", figure_from_spec(BUILTIN_FIGURES["test_card_20cm"]), "D2", lights=["K"])
    return stage


def test_black_back_is_the_bare_source():
    stage = rigged("black")
    (comp,) = stage.lights["K"].components(300)
    assert comp.weight == 1.0 and comp.radius_cm == 2.0
    assert stage.shadow("p", "K", 0).halo_cm == stage.shadow("p", "K", 0).penumbra_cm


def test_spherical_back_reads_as_a_slightly_larger_source():
    (comp,) = rigged("spherical").lights["K"].components(300)
    assert comp.radius_cm == pytest.approx(2.5)


def test_parabolic_back_adds_a_soft_halo_and_a_hot_spot():
    stage = rigged("parabolic")
    direct, beam = stage.lights["K"].components(300)
    assert direct.weight + beam.weight == pytest.approx(1.0)
    geom = stage.shadow("p", "K", 0)
    assert geom.halo_cm > 3 * geom.penumbra_cm
    edge = stage.light_falloff(stage.lights["K"], 0, np.array(150.0), np.array(0.0), beam)
    assert edge < 0.5  # the reflector beam falls off well before the screen edge


def test_radius_softens_the_shadow():
    hard = rigged("black", radius_cm=0.5).shadow("p", "K", 0).penumbra_cm
    soft = rigged("black", radius_cm=5).shadow("p", "K", 0).penumbra_cm
    assert soft == pytest.approx(10 * hard)


def test_size_cm_is_still_a_diameter():
    stage = Stage(300, BANDS, SeededNoise())
    assert stage.rig_light("K", "electric", size_cm=4).radius_cm == 2.0


@pytest.mark.parametrize("bad", [{"back": "chrome"}, {"radius_cm": 0}, {"reflectivity": 1.5}])
def test_bad_lamp_settings_are_refused(bad):
    with pytest.raises(PlanError):
        Stage(300, BANDS, SeededNoise()).rig_light("K", "electric", **bad)


def test_softer_source_widens_the_rendered_edge():
    profile = RenderProfile("t", 320, 180, 300.0)
    def edge_width(stage):
        row = RasterRenderer(profile).render(stage, 0)[77, :, 0].astype(float)
        lo, hi = np.percentile(row, 5), np.percentile(row, 95)
        return int(((row > lo + 0.1 * (hi - lo)) & (row < hi - 0.1 * (hi - lo))).sum())
    assert edge_width(rigged("black", radius_cm=8)) > edge_width(rigged("black", radius_cm=0.5))
