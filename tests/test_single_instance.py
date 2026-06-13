import sys
from unittest.mock import patch

from localwinclip import single_instance


def test_acquire_single_instance_on_non_windows():
    with patch.object(sys, "platform", "linux"):
        assert single_instance.acquire_single_instance() is True
