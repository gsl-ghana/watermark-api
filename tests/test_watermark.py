import pytest
from app.services.watermark import hex_to_rgb, map_font_family, calculate_position

def test_hex_to_rgb_black():
    result = hex_to_rgb("#000000")
    assert result == (0, 0, 0)

def test_hex_to_rgb_white():
    result = hex_to_rgb("#ffffff")
    assert result == (255, 255, 255)

def test_hex_to_rgb_custom():
    result = hex_to_rgb("#5f1717")
    assert result == (95, 23, 23)

def test_hex_to_rgb_without_hash():
    result = hex_to_rgb("ff0000")
    assert result == (255, 0, 0)

def test_hex_to_rgb_invalid():
    with pytest.raises(ValueError):
        hex_to_rgb("invalid")

def test_map_font_family_helvetica():
    result = map_font_family("Helvetica")
    assert result == "helv"

def test_map_font_family_times():
    result = map_font_family("Times")
    assert result == "times-roman"

def test_map_font_family_courier():
    result = map_font_family("Courier")
    assert result == "cour"

def test_map_font_family_unknown_defaults_to_helvetica():
    result = map_font_family("UnknownFont")
    assert result == "helv"

def test_calculate_position_with_top_left():
    action = {
        "top": "0",
        "width": 250,
        "height": 100
    }
    result = calculate_position(action)
    # x = 250 - 250/2 = 125, y = 0 + 100/2 = 50
    assert result == (125, 50)

def test_calculate_position_with_custom_dimensions():
    action = {
        "top": "100",
        "width": 200,
        "height": 150
    }
    result = calculate_position(action)
    # x = 250 - 200/2 = 150, y = 100 + 150/2 = 175
    assert result == (150, 175)
