import sys


def test_versions():
    import monai
    import torch
    assert torch.__version__.startswith("2.7.1") and monai.__version__ == "1.5.2"


def test_no_user_site():
    assert not [p for p in sys.path if ".local" in p]
