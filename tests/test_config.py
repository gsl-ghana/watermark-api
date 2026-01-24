from app.core.config import settings

def test_settings_has_port():
    assert hasattr(settings, 'port')
    assert settings.port == 8000

def test_settings_has_api_keys():
    assert hasattr(settings, 'api_keys_list')
    assert isinstance(settings.api_keys_list, list)
