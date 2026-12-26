"""Regression cases for the English name and organization index."""

from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "entry, expected",
    [
        ("U.S. Securities and Exchange Commission (2021) Investment adviser marketing.",
         "U.S. Securities and Exchange Commission"),
        ("Ahn M et al (2022) Do as I can", "Ahn M"),
        ("Yao S et al. (2023) ReAct", "Yao S"),
        ("Jimenez CE, Yang J (2024) SWE-bench", "Jimenez C E"),
        ("Jimenez, C. E., Yang, J. (2024) SWE-bench", "Jimenez C E"),
        ("Carlos E. Jimenez, John Yang (2024) SWE-bench", "Jimenez C E"),
    ],
)
def test_lead_author(monkeypatch, entry, expected):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from english_indexes import lead_author

    assert lead_author(entry) == expected
