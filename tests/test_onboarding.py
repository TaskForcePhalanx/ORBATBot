"""`utils/onboarding.py` — when a recruit's private channel opens and closes."""
from utils import onboarding as ob

RECRUIT, CADET = '111', '222'
ON = {'enabled': True, 'recruit_role_id': RECRUIT, 'done_role_id': CADET}


def test_opens_only_when_the_recruit_role_is_gained():
    assert ob.should_open(ON, {'9'}, {'9', RECRUIT})
    assert not ob.should_open(ON, {RECRUIT}, {RECRUIT, '9'})   # already had it
    assert not ob.should_open(ON, {'9'}, {'9', '8'})           # unrelated change
    assert not ob.should_open(ON, {RECRUIT}, set())            # lost it


def test_role_ids_may_arrive_as_ints():
    assert ob.should_open(ON, [], [int(RECRUIT)])


def test_off_or_unconfigured_never_opens():
    assert not ob.should_open({**ON, 'enabled': False}, set(), {RECRUIT})
    assert not ob.should_open({**ON, 'recruit_role_id': None}, set(), {RECRUIT})
    assert not ob.should_open(None, set(), {RECRUIT})


def test_closes_on_the_finishing_role_only():
    assert ob.should_close(ON, {RECRUIT, CADET})
    assert not ob.should_close(ON, {RECRUIT})
    assert not ob.should_close({**ON, 'done_role_id': None}, {CADET})
    assert not ob.should_close(None, {CADET})


def test_close_does_not_depend_on_the_feature_being_on():
    # Switching it off must not strand channels that are already open.
    assert ob.should_close({**ON, 'enabled': False}, {CADET})


def test_channel_name_is_discord_shaped():
    assert ob.channel_name('Ann-Marie [TFP]', 1) == 'onboarding-ann-marie-tfp'
    assert ob.channel_name('  Ünï  ', 1) == 'onboarding-n'
    assert len(ob.channel_name('x' * 300, 1)) <= 100


def test_channel_name_falls_back_to_the_id():
    assert ob.channel_name('🎖️🎖️', 123456789) == 'onboarding-456789'
    assert ob.channel_name('', 123456789) == 'onboarding-456789'


def test_parse_ids_keeps_order_and_drops_junk():
    assert ob.parse_ids('1 2,2  x 3') == ['1', '2', '3']
    assert ob.parse_ids(None) == []


def test_greeting_replaces_literally():
    out = ob.render_greeting('Hi {member} / {name} / {server} {x}', '<@1>', 'Ann', 'TFP')
    assert out == 'Hi <@1> / Ann / TFP {x}'
    assert '{' not in ob.render_greeting('', '<@1>', 'Ann', 'TFP')
