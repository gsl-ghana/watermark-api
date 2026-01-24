import pytest
import fitz
from app.services.watermark import hex_to_rgb, map_font_family, calculate_position, apply_watermarks


def create_test_pdf():
    """Create a simple 1-page PDF for testing."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Test PDF Document", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_apply_watermarks_single():
    pdf_bytes = create_test_pdf()
    instructions = {
        "actions": [
            {
                "type": "watermark",
                "text": "Student Copy",
                "width": 250,
                "height": 100,
                "opacity": 0.4,
                "top": "0",
                "fontSize": 24,
                "fontColor": "#5f1717",
                "fontStyle": ["italic", "bold"],
                "fontFamily": "Helvetica"
            }
        ]
    }

    result = apply_watermarks(pdf_bytes, instructions)

    # Verify result is bytes and different from input
    assert isinstance(result, bytes)
    assert len(result) > 0
    assert result != pdf_bytes

    # Verify it's a valid PDF
    doc = fitz.open(stream=result, filetype="pdf")
    assert len(doc) == 1
    doc.close()

def test_apply_watermarks_multiple():
    pdf_bytes = create_test_pdf()
    instructions = {
        "actions": [
            {
                "type": "watermark",
                "text": "Student Copy",
                "width": 250,
                "height": 100,
                "opacity": 0.4,
                "top": "0",
                "fontSize": 24,
                "fontColor": "#5f1717",
                "fontStyle": ["italic", "bold"],
                "fontFamily": "Helvetica"
            },
            {
                "type": "watermark",
                "text": "CONFIDENTIAL",
                "width": 200,
                "height": 50,
                "opacity": 0.3,
                "top": "100",
                "fontSize": 18,
                "fontColor": "#ff0000",
                "fontStyle": ["bold"],
                "fontFamily": "Times",
                "rotation": 90
            }
        ]
    }

    result = apply_watermarks(pdf_bytes, instructions)

    assert isinstance(result, bytes)
    assert len(result) > 0

    doc = fitz.open(stream=result, filetype="pdf")
    assert len(doc) == 1
    doc.close()

def test_hex_to_rgb_black():
    result = hex_to_rgb("#000000")
    assert result == (0.0, 0.0, 0.0)

def test_hex_to_rgb_white():
    result = hex_to_rgb("#ffffff")
    assert result == (1.0, 1.0, 1.0)

def test_hex_to_rgb_custom():
    result = hex_to_rgb("#5f1717")
    assert result == (95/255.0, 23/255.0, 23/255.0)

def test_hex_to_rgb_without_hash():
    result = hex_to_rgb("ff0000")
    assert result == (1.0, 0.0, 0.0)

def test_hex_to_rgb_invalid():
    with pytest.raises(ValueError):
        hex_to_rgb("invalid")

def test_map_font_family_helvetica():
    result = map_font_family("Helvetica")
    assert result == "Helvetica"

def test_map_font_family_times():
    result = map_font_family("Times")
    assert result == "Times-Roman"

def test_map_font_family_courier():
    result = map_font_family("Courier")
    assert result == "Courier"

def test_map_font_family_unknown_defaults_to_helvetica():
    result = map_font_family("UnknownFont")
    assert result == "Helvetica"

def test_map_font_family_helvetica_bold():
    result = map_font_family("Helvetica", is_bold=True)
    assert result == "Helvetica-Bold"

def test_map_font_family_helvetica_italic():
    result = map_font_family("Helvetica", is_italic=True)
    assert result == "Helvetica-Oblique"

def test_map_font_family_helvetica_bold_italic():
    result = map_font_family("Helvetica", is_bold=True, is_italic=True)
    assert result == "Helvetica-BoldOblique"

def test_map_font_family_times_bold_italic():
    result = map_font_family("Times", is_bold=True, is_italic=True)
    assert result == "Times-BoldItalic"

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
