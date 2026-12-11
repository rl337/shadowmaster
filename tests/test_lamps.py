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


def test_layer_cast_by_its_own_soft_lamp_is_blurred_and_grey():
    """Background props cast only by a big soft lamp: wide penumbra, and the key fills the shadow."""
    stage = Stage(300, {"D1": 10.0, "D3": 110.0}, SeededNoise())
    stage.rig_light("K", "electric", position_cm=[0, 0, 300], radius_cm=1, bands=["D1", "D3"])
    stage.rig_light("W", "wash", position_cm=[0, 0, 350], radius_cm=10, intensity=0.8, bands=["D1", "D3"])
    card = figure_from_spec(BUILTIN_FIGURES["test_card_20cm"])
    stage.place_prop("near", card, "D1", x_cm=-60, lights=["K", "W"])
    stage.place_prop("far", card, "D3", x_cm=60, lights=["W"])
    assert stage.shadow("far", "W", 0).penumbra_cm > 5 * stage.shadow("near", "K", 0).penumbra_cm
    profile = RenderProfile("t", 400, 225, 300.0)
    frame = RasterRenderer(profile).render(stage, 0).astype(float).mean(axis=2)
    k = profile.px_per_cm
    row = int(profile.height / 2 - 12 * k)
    near = frame[row, int((150 - 61) * k)]
    far = frame[row, int((150 + 60 * 350 / 240) * k)]
    assert near < 20 < far < frame[row, int(150 * k)]


def test_size_override_sets_the_radius():
    light = Stage(300, BANDS, SeededNoise()).rig_light("K", "electric", radius_cm=1)
    light.size_cm = 6
    assert light.radius_cm == 3


def test_off_centre_projector_keystones_and_fills_the_screen():
    from shadowmaster.render.acetate import Projection

    proj = Projection((-110, 10, 300), (0, 15), 520, 520 * 0.66)
    near, far = proj.to_screen(-1, 0), proj.to_screen(1, 0)
    # The image spreads further on the side away from the projector.
    assert abs(far[0] - 0) > abs(near[0] - 0)
    assert proj.to_screen(1, 1)[1] - proj.to_screen(1, -1)[1] > proj.to_screen(-1, 1)[1] - proj.to_screen(-1, -1)[1]
    xs, ys = np.meshgrid(np.linspace(-200, 200, 41), np.linspace(-112, 112, 23))
    u, v, irr = proj.sheet_coords(xs, ys)
    assert (np.abs(u) <= 1).all() and (np.abs(v) <= 1).all()   # covers the whole 400 x 225 screen
    assert irr[11, 0] > irr[11, -1]                             # the near side is brighter
    u0, v0, irr0 = proj.sheet_coords(np.array(0.0), np.array(15.0))
    assert abs(float(u0)) < 1e-9 and abs(float(v0)) < 1e-9 and abs(float(irr0) - 1) < 1e-9


def test_slide_change_holds_from_before_the_shot():
    from shadowmaster.render.acetate import build_tray

    doc = {"extent": [-100, 30, -80, 45], "rivers": {}, "places": {}}
    tray = build_tray(doc, {"a": {"center": [-90, 38], "span_deg": 10}, "b": {"center": [-85, 38], "span_deg": 10}}, "a")
    tray.show("b", -5000)   # changed in an earlier shot
    assert tray.showing(0).name == "b"
    with pytest.raises(PlanError):
        tray.show("c", 0)


def test_a_prop_behind_a_lamp_casts_no_shadow_from_it():
    stage = Stage(300, {"D1": 10.0, "D5": 340.0}, SeededNoise())
    stage.rig_light("O", "electric", position_cm=[110, 0, 300])
    stage.rig_light("K", "electric", position_cm=[0, 0, 750])
    stage.place_prop("p", figure_from_spec(BUILTIN_FIGURES["test_card_20cm"]), "D5", lights=["O", "K"], scale=0.5)
    assert stage.shadow("p", "O", 0) is None
    geom = stage.shadow("p", "K", 0)
    assert geom is not None and geom.scale == pytest.approx(750 / 410)
    ys = [y for o, _ in geom.parts.values() for _, y in o]
    assert max(ys) - min(ys) == pytest.approx(20 * 0.5 * 750 / 410)


def test_spotlight_cone_cuts_off_outside_its_beam():
    stage = Stage(300, BANDS, SeededNoise())
    light = stage.rig_light("K", "electric", position_cm=[0, 0, 750], beam_deg=36, beam_soft_deg=2)
    inside = stage.light_falloff(light, 0, np.array(150.0), np.array(0.0))
    outside = stage.light_falloff(light, 0, np.array(300.0), np.array(0.0))
    assert inside > 0.9 and outside == 0


def test_rod_shows_below_the_puppet_but_not_in_its_measured_extent():
    spec = {"id": "calf", "parts": [{"name": "body", "outline": [(-5, 4), (5, 4), (5, 10), (-5, 10)]}],
            "rods": [{"part": "body", "at": [0, 4], "length": 30, "width": 1}]}
    stage = Stage(300, BANDS, SeededNoise())
    stage.rig_light("K", "electric", position_cm=[0, 0, 300], bands=["D0"])
    stage.place_prop("calf", figure_from_spec(spec), "D0", lights=["K"])
    geom = stage.shadow("calf", "K", 0)
    assert "rod0" in geom.parts
    rod_ys = [y for _, y in geom.parts["rod0"][0]]
    assert min(rod_ys) == pytest.approx(-26) and geom.bbox[1] == pytest.approx(4)


def test_map_sheets_carry_no_lettering():
    """The piece projects no text (the closed captions carry the words): a city is a bare dot."""
    import numpy as np

    from shadowmaster.render.acetate import CITY_CM, AcetateRenderer, build_tray

    doc = {"extent": [-100.0, 30.0, -80.0, 50.0], "rivers": {}, "places": {},
           "cities": {"longname": {"name": "A Very Long City Name Indeed", "at": [-90.0, 40.0]}}}
    tray = build_tray(doc, {"map": {"center": [-90.0, 40.0], "span_deg": 20}}, None)
    renderer = AcetateRenderer(64, 36, 1.0, 64, 36)
    sheet = renderer._sheet(tray, tray.sheets["map"], ())
    w, h, k = renderer._sheet_px(tray)
    ink = np.argwhere(sheet[..., 0] < 0.9)
    cy, cx = (h - 1) / 2, (w - 1) / 2
    reach = np.hypot(ink[:, 0] - cy, ink[:, 1] - cx).max()
    assert reach < CITY_CM * k * 2, "ink beyond the city dot: a label is being lettered"
