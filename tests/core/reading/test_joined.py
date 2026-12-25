"""Things joined one to another."""

from euterpes.core.reading.joined import Joined


def test_what_is_joined_through_others_is_one_set_and_the_rest_stands_alone():
    joined = Joined(6)
    for first, second in ((4, 1), (5, 4), (2, 3)):
        joined.join(first, second)
    assert joined.sets() == [[0], [1, 4, 5], [2, 3]]
