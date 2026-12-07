"""Tests for the cleaning helpers. Run with: pytest"""

import pandas as pd
import pytest

from kalimati import cleaner


@pytest.mark.parametrize("text, expected", [
    ("रू ६५.००", 65.0),
    ("रू १,०००.००", 1000.0),
    ("रू २,६००.५०", 2600.5),
    ("Rs 1,000.00", 1000.0),
    ("Rs 75.50", 75.5),
    ("", None),
    ("-", None),
])
def test_parse_price(text, expected):
    assert cleaner.parse_price(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("के.जी.", "kg"),
    ("केजी", "kg"),
    ("के जी", "kg"),
    ("के.जी", "kg"),
    ("के‍.जी", "kg"),      # zero-width joiner hidden inside
    ("KG", "kg"),
    ("Kg", "kg"),
    ("दर्जन", "dozen"),
    ("Per Dozen", "dozen"),
    ("Doz", "dozen"),
    ("प्रति गोटा", "piece"),
    ("1 Pc", "piece"),
])
def test_normalise_unit(text, expected):
    assert cleaner.normalise_unit(text) == expected


@pytest.mark.parametrize("name, expected", [
    ("Tomato Big(Nepali)", "vegetable"),
    ("Apple(Jumla)", "fruit"),
    ("Pineapple", "fruit"),
    ("Chilli Green(Akbare)", "spice_herb"),
    ("Fish Fresh(Rahu)", "fish"),
    ("Tofu", "other"),
    (None, "unknown"),
])
def test_categorise(name, expected):
    assert cleaner.categorise(name) == expected


def test_parse_price_table():
    html = """
    <table id="commodityPriceParticular"><thead><tr><th>x</th></tr></thead><tbody>
      <tr><td>आलु सेतो</td><td>के.जी.</td><td>रू ३२.००</td><td>रू ३५.००</td><td>रू ३३.५०</td></tr>
    </tbody></table>"""
    assert cleaner.parse_price_table(html) == [["आलु सेतो", "के.जी.", "रू ३२.००", "रू ३५.००", "रू ३३.५०"]]
    assert cleaner.parse_price_table("<html></html>") == []


def test_clean_types_and_checks():
    raw = pd.DataFrame({
        "price_date": ["2026-10-15", "2026-10-15", "2026-10-15"],
        "name_np": ["आलु सेतो", "केरा(नेपाली)", "आलु सेतो"],          # last row is a duplicate
        "unit_raw": ["के.जी.", "दर्जन", "के.जी."],
        "min_raw": ["रू ३२.००", "रू १००.००", "रू ३२.००"],
        "max_raw": ["रू ३५.००", "रू १५०.००", "रू ३५.००"],
        "avg_raw": ["रू ३३.५०", "रू १२५.००", "रू ३३.५०"],
        "name_en": ["Potato White", "Banana(Nepali)", "Potato White"],
    })
    df = cleaner.clean(raw)
    assert len(df) == 2
    potato = df[df["name_en"] == "Potato White"].iloc[0]
    assert (potato["min_price"], potato["max_price"], potato["avg_price"]) == (32.0, 35.0, 33.5)
    assert potato["unit"] == "kg" and potato["category"] == "vegetable"
    assert df[df["name_en"] == "Banana(Nepali)"].iloc[0]["unit"] == "dozen"
    assert df["range_ok"].all()
