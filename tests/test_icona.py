from homeassistant.loader import DATA_CUSTOM_COMPONENTS
from homeassistant.setup import async_setup_component
async def test_icona(hass, hass_client):
    hass.data.pop(DATA_CUSTOM_COMPONENTS, None)
    assert await async_setup_component(hass, "brands", {})
    c = await hass_client()
    for n in ("icon.png", "icon@2x.png", "logo.png", "dark_icon.png"):
        r = await c.get(f"/api/brands/integration/gino_il_braccino/{n}")
        assert r.status == 200 and (await r.read())[:4] == b"\x89PNG"
