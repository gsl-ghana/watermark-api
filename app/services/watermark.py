import re


def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    """
    Convert hex color string to RGB tuple normalized to 0-1 range.

    Args:
        hex_color: Hex color string (e.g., "#ff0000" or "ff0000")

    Returns:
        Tuple of (r, g, b) values (0-1)

    Raises:
        ValueError: If hex_color is invalid
    """
    # Remove leading # if present
    hex_color = hex_color.lstrip("#")

    # Validate hex format
    if not re.match(r'^[0-9a-fA-F]{6}$', hex_color):
        raise ValueError(f"Invalid hex color: {hex_color}")

    # Convert to RGB (0-255)
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    # Normalize to 0-1 range for PyMuPDF
    return (r / 255.0, g / 255.0, b / 255.0)


def map_font_family(family: str, is_bold: bool = False, is_italic: bool = False) -> str:
    """
    Map Nutrient font family names to PyMuPDF font constants.

    Args:
        family: Font family name (e.g., "Helvetica", "Times", "Courier")
        is_bold: Whether font should be bold
        is_italic: Whether font should be italic

    Returns:
        PyMuPDF font name constant
    """
    # Base font mapping
    font_map = {
        "Helvetica": "Helvetica",
        "Times": "Times-Roman",
        "Courier": "Courier",
    }

    base_font = font_map.get(family, "Helvetica")

    # Special handling for Times fonts which use different naming
    if family == "Times":
        if is_bold and is_italic:
            return "Times-BoldItalic"
        elif is_bold:
            return "Times-Bold"
        elif is_italic:
            return "Times-Italic"
        else:
            return base_font

    # Apply style modifiers for Helvetica and Courier
    if is_bold and is_italic:
        return f"{base_font}-BoldOblique"
    elif is_bold:
        return f"{base_font}-Bold"
    elif is_italic:
        return f"{base_font}-Oblique"
    else:
        return base_font


def calculate_position(action: dict) -> tuple[float, float]:
    """
    Calculate position for watermark on page.

    Nutrient uses 'top' as vertical position from top,
    and we center horizontally based on width.

    Args:
        action: Watermark action dict with 'top', 'width', 'height'

    Returns:
        Tuple of (x, y) coordinates for PyMuPDF
    """
    top = float(action.get("top", 0))
    width = float(action.get("width", 100))
    height = float(action.get("height", 50))

    # Center horizontally on 500px wide page
    x = 250 - (width / 2)
    # Position from top, centering watermark vertically
    y = top + (height / 2)

    return (x, y)


def apply_watermarks(pdf_bytes: bytes, instructions: dict) -> bytes:
    """
    Apply watermarks to PDF using PyMuPDF.

    Args:
        pdf_bytes: Input PDF as bytes
        instructions: Watermark instructions dict

    Returns:
        Watermarked PDF as bytes
    """
    import fitz

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    for action in instructions.get('actions', []):
        if action['type'] == 'watermark':
            # Extract parameters
            text = action['text']
            font_size = action.get('fontSize', 12)
            color = hex_to_rgb(action.get('fontColor', '#000000'))
            opacity = action.get('opacity', 1.0)
            rotation = action.get('rotation', 0)
            font_family = action.get('fontFamily', 'Helvetica')
            is_bold = 'bold' in action.get('fontStyle', [])
            is_italic = 'italic' in action.get('fontStyle', [])

            # Map font family with style
            font_name = map_font_family(font_family, is_bold, is_italic)

            # Calculate position
            x, y = calculate_position(action)

            # Apply to all pages
            for page in doc:
                point = (x, y)
                page.insert_text(
                    point=point,
                    text=text,
                    fontsize=font_size,
                    color=color,
                    fill_opacity=opacity,
                    rotate=rotation,
                    fontname=font_name
                )

    result = doc.tobytes()
    doc.close()

    return result
