import pytest
from app.services.watermark import hex_to_rgb, map_font_family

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
