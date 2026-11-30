"""A contractor with no credits and an empty vault must never be stuck: Earth Command fronts fuel
(repaid from later earnings) and a local salvage broker buys depot cargo on-site."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-test-"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from deepcycle import sim  # noqa: E402
from deepcycle.data import upgrades as U  # noqa: E402
from deepcycle.state import GameState, new_game  # noqa: E402


def run(s, seconds, step=0.25):
    for _ in range(int(seconds / step)):
        sim.update(s, step)


def broke_state():
    s = new_game()
    s.credits = 0.0
    s.vault.clear()
    s.ingots.clear()
    s.planets["luna"]["depot"] = {"iron": 30, "titanium": 6}
    return s


def test_broke_contractor_dispatches_on_credit_and_recovers():
    s = broke_state()
    fuel = sim.fuel_cost(s, "luna")
    ok, msg = sim.dispatch(s, 0, "luna")
    assert not ok and "fuel" in msg
    assert sim.short_on_fuel(s)
    assert sim.advance_block(s, "luna") is None
    ok, msg = sim.dispatch(s, 0, "luna", advance=True)
    assert ok, msg
    assert s.credits == 0 and abs(s.debt - fuel * (1 + U.FUEL_ADVANCE_FEE)) < 1e-6
    ship = s.fleet["ships"][0]
    run(s, ship["total"] * 2.5 + 5)
    assert ship["state"] == "idle" and s.vault.get("iron", 0) > 0
    debt = s.debt
    got = sim.sell(s, "iron", s.vault["iron"]) + sim.sell(s, "titanium", s.vault.get("titanium", 0))
    repaid = min(debt, got * U.DEBT_REPAY_SHARE)
    assert abs((debt - s.debt) - repaid) < 1e-6
    assert abs(s.credits - (got - repaid)) < 1e-6
    # the haul pays for the next run outright
    assert s.credits >= fuel


def test_advance_covers_only_the_shortfall():
    s = broke_state()
    fuel = sim.fuel_cost(s, "luna")
    s.credits = fuel - 20
    ok, _ = sim.dispatch(s, 0, "luna", advance=True)
    assert ok and s.credits == 0 and abs(s.debt - 20 * (1 + U.FUEL_ADVANCE_FEE)) < 1e-6
    # with enough cash, no advance is taken even if asked for
    s2 = new_game()
    s2.planets["luna"]["depot"] = {"iron": 5}
    ok, _ = sim.dispatch(s2, 0, "luna", advance=True)
    assert ok and s2.debt == 0


def test_advances_are_refused_for_empty_depots_and_beyond_the_credit_line():
    s = broke_state()
    s.planets["luna"]["depot"] = {}
    assert sim.advance_block(s, "luna") == "the depot is empty"
    assert not sim.dispatch(s, 0, "luna", advance=True)[0]
    s.planets["luna"]["depot"] = {"iron": 10}
    s.debt = sim.advance_cap(s)
    assert "credit line" in sim.advance_block(s, "luna")
    assert not sim.dispatch(s, 0, "luna", advance=True)[0]
    # ...but the on-site broker still turns the cargo into cash, which repays the line
    ok, _ = sim.sell_on_site(s, "luna")
    assert ok and s.debt < sim.advance_cap(s)


def test_on_site_sale_pays_a_fraction_of_market_without_a_freighter():
    s = broke_state()
    expected = (sim.price(s, "iron") * 30 + sim.price(s, "titanium") * 6) * U.ON_SITE_SALE_RATE
    assert abs(sim.on_site_value(s, "luna") - expected) < 1e-6
    ok, msg = sim.sell_on_site(s, "luna")
    assert ok and "40%" in msg
    assert not s.planets["luna"]["depot"] and abs(s.credits - expected) < 1e-6
    assert s.fleet["ships"][0]["state"] == "idle"
    assert not sim.sell_on_site(s, "luna")[0]
    # outpost-refined ingots in a depot sell at the ingot price
    s.planets["luna"]["depot"] = {"iron:i": 4}
    assert abs(sim.on_site_value(s, "luna") - sim.price(s, "iron", True) * 4 * U.ON_SITE_SALE_RATE) < 1e-6


def test_second_sky_depots_sell_on_site_at_the_concord_rate():
    s = new_game()
    s.fold_open = True
    s.planets["kesh"]["unlocked"] = True
    s.planets["kesh"]["depot"] = {"skyiron": 10}
    value = sim.on_site_value(s, "kesh")
    assert abs(value - sim.concord_price(s, "skyiron") * 10 * U.ON_SITE_SALE_RATE) < 1e-6
    assert value < sim.price(s, "skyiron") * 10 * U.ON_SITE_SALE_RATE   # not Earth's 3x price


def test_debt_repayment_persistence_and_rebirth(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s = new_game()
    s.credits = 0
    s.debt = 100.0
    s.add_credits(80)                        # half garnished
    assert s.debt == 60.0 and s.credits == 40.0
    s.add_credits(500, earned=False)         # refunds and starting grants are not garnished
    assert s.debt == 60.0 and s.credits == 540.0
    s.save()
    assert GameState.load(s.slot).debt == 60.0
    assert s.repay_debt() == 60.0 and s.debt == 0 and s.credits == 480.0
    s.debt = 75.0
    s.completed_projects = [mp["key"] for mp in U.MEGAPROJECTS]
    assert sim.rebirth(s).debt == 0


def test_autopilot_never_borrows():
    s = broke_state()
    s.fleet["autopilot"] = True
    run(s, 10)
    assert s.debt == 0 and all(ship["state"] == "idle" for ship in s.fleet["ships"])


# --- the contract board always offers a field job you can do ------------------------------------
def test_board_always_offers_a_doable_field_job():
    s = new_game()
    s.credits = 0
    sim.fill_board(s)
    for _ in range(int(2 * 3600 / 0.5)):               # two hours of offers expiring and refilling
        sim.update(s, 0.5)
        assert any(sim.doable_field_job(s, c) for c in s.contracts["available"])
    # taking the field job posts another one straight away
    job = next(c for c in s.contracts["available"] if sim.doable_field_job(s, c))
    assert sim.accept_contract(s, job["id"])[0]
    assert any(sim.doable_field_job(s, c) for c in s.contracts["available"])


def test_older_boards_without_a_field_job_get_one():
    s = new_game()
    s.contracts["available"] = [sim.gen_contract(s, "delivery") for _ in range(sim.BOARD_SIZE)]
    soonest = min(s.contracts["available"], key=lambda c: c["expires"])
    sim.fill_board(s)
    board = s.contracts["available"]
    assert len(board) == sim.BOARD_SIZE and soonest not in board
    assert sum(1 for c in board if sim.doable_field_job(s, c)) == 1


def test_guaranteed_harvest_jobs_match_the_rigs_gear():
    s = new_game()                                       # Luna only, no Percussion Drill Head yet
    assert not sim.field_ready(s, "titanium") and sim.field_ready(s, "iron")
    for _ in range(300):
        c = sim.gen_contract(s, "harvest", easy=True)
        assert c["ore"] != "titanium" and sim.doable_field_job(s, c)
    s.gear.add("percussion")
    s.invalidate()
    assert sim.field_ready(s, "titanium")
    assert "titanium" in {sim.gen_contract(s, "harvest", easy=True)["ore"] for _ in range(300)}
    # risky ores (heat spikes, detonations, crushing weight) are never the guaranteed job
    for key in ("pyro", "spark", "neutronium", "sunstone"):
        assert not sim.field_ready(s, key)
