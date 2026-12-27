import json

import numpy as np
from hypothesis import given
from hypothesis import strategies as st

from engine.info import engine_info

seeds = st.integers(min_value=0, max_value=2**32 - 1)


@given(seeds)
def test_same_seed_gives_same_result(seed):
    assert engine_info(seed) == engine_info(seed)


def test_different_seeds_give_different_samples():
    assert engine_info(1)["sample"] != engine_info(2)["sample"]


@given(seeds)
def test_result_survives_json_unchanged(seed):
    # The browser receives JSON, so no precision may be lost on the way.
    info = engine_info(seed)
    assert json.loads(json.dumps(info)) == info


def test_reports_the_running_numpy():
    assert engine_info(0)["numpy"] == np.__version__
