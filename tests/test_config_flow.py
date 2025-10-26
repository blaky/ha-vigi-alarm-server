"""Test the TP-Link Vigi Alarm Server config flow."""
from unittest.mock import patch

import pytest

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.vigi_alarm_server.const import DOMAIN, CONF_PORT, DEFAULT_PORT


async def test_form(hass: HomeAssistant) -> None:
    """Test we get the form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {}

    with patch(
        "custom_components.vigi_alarm_server.async_setup_entry",
        return_value=True,
    ) as mock_setup_entry:
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PORT: 8888,
            },
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Vigi Alarm Server (Port 8888)"
    assert result2["data"] == {
        CONF_PORT: 8888,
    }
    assert len(mock_setup_entry.mock_calls) == 1


async def test_form_with_custom_port(hass: HomeAssistant) -> None:
    """Test we can configure with a custom port."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.vigi_alarm_server.async_setup_entry",
        return_value=True,
    ):
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_PORT: 9999,
            },
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert result2["title"] == "Vigi Alarm Server (Port 9999)"
    assert result2["data"] == {
        CONF_PORT: 9999,
    }


async def test_form_port_already_configured(hass: HomeAssistant) -> None:
    """Test we handle port already configured."""
    # Create a config entry with port 8888
    entry = config_entries.ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="Vigi Alarm Server (Port 8888)",
        data={CONF_PORT: 8888},
        source=config_entries.SOURCE_USER,
        unique_id=None,
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result2 = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_PORT: 8888,
        },
    )

    assert result2["type"] == FlowResultType.FORM
    assert result2["errors"] == {"base": "port_already_configured"}


async def test_options_flow(hass: HomeAssistant) -> None:
    """Test options flow."""
    entry = config_entries.ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="Vigi Alarm Server (Port 8888)",
        data={CONF_PORT: 8888},
        source=config_entries.SOURCE_USER,
        unique_id=None,
    )
    entry.add_to_hass(hass)

    with patch(
        "custom_components.vigi_alarm_server.async_setup_entry",
        return_value=True,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"

    with patch(
        "custom_components.vigi_alarm_server.async_setup_entry",
        return_value=True,
    ):
        result2 = await hass.config_entries.options.async_configure(
            result["flow_id"],
            user_input={CONF_PORT: 9999},
        )
        await hass.async_block_till_done()

    assert result2["type"] == FlowResultType.CREATE_ENTRY
    assert entry.data == {CONF_PORT: 9999}


async def test_options_flow_port_already_configured(hass: HomeAssistant) -> None:
    """Test options flow with port already configured by another instance."""
    # Create first entry with port 8888
    entry1 = config_entries.ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="Vigi Alarm Server (Port 8888)",
        data={CONF_PORT: 8888},
        source=config_entries.SOURCE_USER,
        unique_id=None,
    )
    entry1.add_to_hass(hass)

    # Create second entry with port 9999
    entry2 = config_entries.ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="Vigi Alarm Server (Port 9999)",
        data={CONF_PORT: 9999},
        source=config_entries.SOURCE_USER,
        unique_id=None,
    )
    entry2.add_to_hass(hass)

    with patch(
        "custom_components.vigi_alarm_server.async_setup_entry",
        return_value=True,
    ):
        await hass.config_entries.async_setup(entry2.entry_id)
        await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry2.entry_id)

    # Try to change to port 8888 which is already used by entry1
    result2 = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={CONF_PORT: 8888},
    )

    assert result2["type"] == FlowResultType.FORM
    assert result2["errors"] == {"base": "port_already_configured"}
