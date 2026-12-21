"""STEINEL onboarding. MQTT owns the discovered entities."""


async def async_setup_entry(hass, entry):
    """The sensor publishes directly to the broker after provisioning."""
    return True


async def async_unload_entry(hass, entry):
    """Removing this record leaves the sensor configuration intact."""
    return True
