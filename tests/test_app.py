import pytest

from app import capitalize_text, format_syn, map_vehicle_data, parse_model_year

# --- capitalize_text ---


def test_capitalize_text_normal():
    assert capitalize_text("volkswagen golf") == "Volkswagen Golf"


def test_capitalize_text_empty():
    assert capitalize_text("") == ""


def test_capitalize_text_single_word():
    assert capitalize_text("ford") == "Ford"


def test_capitalize_text_already_mixed():
    assert capitalize_text("BMW M3") == "Bmw M3"


# --- format_syn ---


def test_format_syn_godkendt():
    result = format_syn({"date": "2024-03-15", "result": "Godkendt"})
    assert result == "15.03.2024"
    assert "omsyn" not in result


def test_format_syn_ikke_godkendt():
    result = format_syn({"date": "2024-03-15", "result": "Ikke godkendt"})
    assert result == "15.03.2024 omsyn"


@pytest.mark.parametrize("value", [None, "tekst", 42])
def test_format_syn_not_dict_returns_empty(value):
    assert format_syn(value) == ""


def test_format_syn_empty_date_no_omsyn():
    result = format_syn({"date": "", "result": "Ikke godkendt"})
    assert result == ""


def test_format_syn_iso_datetime():
    result = format_syn({"date": "2023-07-20T00:00:00Z", "result": "Godkendt"})
    assert result == "20.07.2023"


# --- parse_model_year ---


@pytest.mark.parametrize(
    "reg, fallback, expected",
    [
        ("2019-06-01", None, 2019),
        ("2021-01-15+01:00", None, 2021),
        ("", 2018, 2018),
        (None, 2020, 2020),
        ("ikke-en-dato", 2015, 2015),
    ],
)
def test_parse_model_year(reg, fallback, expected):
    assert parse_model_year(reg, fallback) == expected


# --- map_vehicle_data ---


def test_map_vehicle_data_make_model_capitalized():
    data = {
        "make": "volkswagen",
        "model": "golf",
        "first_registration": "2020-05-01",
        "mot_info": {"date": "2024-01-10", "result": "Godkendt"},
    }
    result = map_vehicle_data(data)
    assert result["make"] == "Volkswagen"
    assert result["model"] == "Golf"
    assert result["model_display"] == "Volkswagen Golf"


def test_map_vehicle_data_model_year_from_registration():
    data = {"make": "ford", "model": "focus", "first_registration": "2018-03-01"}
    result = map_vehicle_data(data)
    assert result["model_year"] == 2018


def test_map_vehicle_data_syn_omsyn():
    data = {
        "make": "toyota",
        "model": "yaris",
        "mot_info": {"date": "2023-06-01", "result": "Ikke godkendt"},
    }
    result = map_vehicle_data(data)
    assert "omsyn" in result["syn"]


def test_map_vehicle_data_empty_make_model():
    data = {"make": "", "model": ""}
    result = map_vehicle_data(data)
    assert result["make"] == ""
    assert result["model"] == ""
    assert result["model_display"] == ""


def test_map_vehicle_data_wanted_fields_present():
    data = {
        "make": "peugeot",
        "model": "308",
        "registration_number": "AB12345",
        "fuel_type": "benzin",
    }
    result = map_vehicle_data(data)
    assert "registration_number" in result
    assert "fuel_type" in result
    assert result["registration_number"] == "AB12345"
