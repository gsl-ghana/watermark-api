import re


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """
    Convert hex color string to RGB tuple.

    Args:
        hex_color: Hex color string (e.g., "#ff0000" or "ff0000")

    Returns:
        Tuple of (r, g, b) values (0-255)

    Raises:
        ValueError: If hex_color is invalid
    """
    # Remove leading # if present
    hex_color = hex_color.lstrip("#")

    # Validate hex format
    if not re.match(r'^[0-9a-fA-F]{6}$', hex_color):
        raise ValueError(f"Invalid hex color: {hex_color}")

    # Convert to RGB
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    return (r, g, b)


def map_font_family(family: str) -> str:
    """
    Map Nutrient font family names to PyMuPDF font constants.

    Args:
        family: Font family name (e.g., "Helvetica", "Times", "Courier")

    Returns:
        PyMuPDF font name constant
    """
    font_map = {
        "Helvetica": "helv",
        "Times": "times-roman",
        "Courier": "cour",
    }
    return font_map.get(family, "helv")  # Default to Helvetica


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
