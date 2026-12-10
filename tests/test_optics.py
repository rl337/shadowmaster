import pytest

from shadowmaster import optics
from shadowmaster.noise import SeededNoise

# The stage-standard table in scene-props: lamp 300 cm behind the screen.
BANDS = [("D0", 0, 1.00, 0.0), ("D1", 10, 1.03, 0.3), ("D2", 45, 1.18, 1.8), ("D3", 110, 1.58, 5.8), ("D4", 200, 3.00, 20.0)]


@pytest.mark.parametrize("band,depth,scale,shift10", BANDS)
def test_band_table(band, depth, scale, shift10):
    assert optics.scale(300, depth) == pytest.approx(scale, abs=0.005)
    assert abs(optics.shift_for_lamp_move(10, 300, depth)) == pytest.approx(shift10, abs=0.05)


def test_penumbra_grows_with_depth():
    widths = [optics.penumbra(2, 300, d) for _, d, _, _ in BANDS]
    assert widths == sorted(widths) and widths[0] == 0


def test_project_point_light_through_prop():
    assert optics.project((10, 0), 150, (0, 0, 300)) == (20, 0)


def test_prop_behind_lamp_is_rejected():
    with pytest.raises(Exception):
        optics.scale(300, 300)


def test_flicker_noise_is_a_pure_function_of_seed_and_time():
    a, b = SeededNoise(), SeededNoise()
    assert [a.value(7, t / 4) for t in range(40)] == [b.value(7, t / 4) for t in range(40)]
    assert any(a.value(7, t) != a.value(8, t) for t in range(10))
    assert all(-1 <= a.value(3, t / 3) <= 1 for t in range(100))
