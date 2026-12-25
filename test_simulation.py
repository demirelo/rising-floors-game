"""Tests for the simulation and the web app. Run: pytest"""
import random

import numpy as np
import pytest

from app import app
from simulation import run_simulation

PARAMS = {
    'slope': 2e-5, 'tier_width': 10000, 'buy_fee': 0.02, 'sell_fee': 0.035,
    'borrow_fee': 0.015, 'ltv': 0.99, 'pulse_drain': 0.04, 'num_loopers': 20,
    'num_hodlers': 20, 'num_arb_bots': 10, 'simulation_duration': 300,
    'initial_usdc_loopers': 1000, 'initial_usdc_hodlers': 500, 'initial_usdc_arb_bots': 5000,
    'floor_tokens': 10000.0, 'initial_lf': 10000.0,
    'floor_fee_rate': 0.55, 'staker_fee_rate': 0.4, 'dev_fee_rate': 0.05,
}


@pytest.mark.parametrize('seed', range(5))
@pytest.mark.parametrize('loopers_usdc', [1000, 50000])
def test_floor_never_falls_and_market_is_above_it(seed, loopers_usdc):
    random.seed(seed)
    result = run_simulation({**PARAMS, 'initial_usdc_loopers': loopers_usdc})
    floor, market = np.array(result['floor_price']), np.array(result['market_price'])
    assert len(floor) == PARAMS['simulation_duration']
    assert (np.diff(floor) >= -1e-9).all()
    assert (market >= floor - 1e-9).all()


def test_page_and_run():
    client = app.test_client()
    assert client.get('/').status_code == 200
    assert client.get('/bonding-curve').status_code == 200
    response = client.post('/run', data={'simulation_duration': 50})
    assert response.status_code == 200
    assert len(response.get_json()['time']) == 50
