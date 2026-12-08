"""What `/poll` accepts. Stdlib only, via utils/polls.py."""

import pytest

from utils.polls import ANSWER_MAX, QUESTION_MAX, clean_poll


def test_blank_options_are_dropped_and_order_kept():
    q, a, h = clean_poll(' Night? ', ['Fri', None, ' Sat ', ''], None)
    assert (q, a, h) == ('Night?', ['Fri', 'Sat'], 24)


@pytest.mark.parametrize('answers', [['only'], [None, ' '], []])
def test_needs_two_answers(answers):
    with pytest.raises(ValueError):
        clean_poll('q', answers, 24)


def test_ten_ok_eleven_refused():
    clean_poll('q', [str(i) for i in range(10)], 24)
    with pytest.raises(ValueError):
        clean_poll('q', [str(i) for i in range(11)], 24)


def test_duplicates_ignore_case():
    with pytest.raises(ValueError):
        clean_poll('q', ['Yes', 'yes'], 24)


def test_length_limits():
    clean_poll('q' * QUESTION_MAX, ['a' * ANSWER_MAX, 'b'], 24)
    with pytest.raises(ValueError):
        clean_poll('q' * (QUESTION_MAX + 1), ['a', 'b'], 24)
    with pytest.raises(ValueError):
        clean_poll('q', ['a' * (ANSWER_MAX + 1), 'b'], 24)
    with pytest.raises(ValueError):
        clean_poll('  ', ['a', 'b'], 24)


@pytest.mark.parametrize('hours', [0, 769, -1])
def test_duration_bounds(hours):
    with pytest.raises(ValueError):
        clean_poll('q', ['a', 'b'], hours)


def test_duration_edges_ok():
    assert clean_poll('q', ['a', 'b'], 1)[2] == 1
    assert clean_poll('q', ['a', 'b'], 768)[2] == 768
