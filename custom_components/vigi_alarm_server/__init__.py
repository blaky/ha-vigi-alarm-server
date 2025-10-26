"""The TP-Link Vigi Alarm Server integration."""
from __future__ import annotations

import asyncio
import json
import logging
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, DEFAULT_PORT, CONF_PORT

_LOGGER = logging.getLogger(__name__)
PLATFORMS: list[str] = [Platform.SENSOR]

# Configuration schema for YAML setup (deprecated, but kept for backwards compatibility)
CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema({})
    },
    extra=vol.ALLOW_EXTRA,
)

async def async_setup(hass: HomeAssistant, config: dict):
    """Set up the Vigi Alarm Server component from YAML (deprecated)."""
    if DOMAIN not in config:
        return True
        
    # Always use default port for YAML setup
    port = DEFAULT_PORT
    server = VigiHttpAlarmServer(hass, port)
    
    # Store server instance
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["server"] = server
    
    # Start the server
    await server.start()
    
    # Load sensor platform
    await hass.helpers.discovery.async_load_platform("sensor", DOMAIN, {}, config)
    
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Vigi Alarm Server from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    
    # Get port from config entry
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)
    
    # Create and start server
    server = VigiHttpAlarmServer(hass, port)
    await server.start()
    
    # Store server instance with entry_id as key
    hass.data[DOMAIN][entry.entry_id] = {
        "server": server,
    }
    
    # Forward the setup to the sensor platform
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # Unload platforms
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    
    if unload_ok:
        # Stop and remove server
        entry_data = hass.data[DOMAIN].pop(entry.entry_id)
        server = entry_data["server"]
        await server.stop()
    
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry."""
    await async_unload_entry(hass, entry)
    await async_setup_entry(hass, entry)

class VigiHttpAlarmServer:
    """Server to handle incoming requests."""
    
    def __init__(self, hass, port):
        self.hass = hass
        self.port = port
        self.server = None
        
    async def start(self):
        """Start the server."""
        self.server = await asyncio.start_server(
            self.handle_client, '0.0.0.0', self.port
        )
        _LOGGER.info(f"Server started on port {self.port}")
        
    async def stop(self):
        """Stop the server."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            
    async def handle_client(self, reader, writer):
        """Handle incoming client connections."""
        try:
            data = await reader.read(1024)
            message = data.decode()
            
            _LOGGER.debug(f"Received raw message: {message}")  # Log first 200 chars

            if message is None or message.strip() == "":
                _LOGGER.info("Received empty message")
                writer.close()
                await writer.wait_closed()
                return
            
            # Extract JSON body from HTTP request
            # HTTP requests have headers followed by empty line, then body
            json_body = message
            if '\r\n\r\n' in message:
                # Split headers and body
                json_body = message.split('\r\n\r\n', 1)[1]
            elif '\n\n' in message:
                # Handle Unix-style line endings
                json_body = message.split('\n\n', 1)[1]
            
            _LOGGER.debug(f"Extracted JSON body: {json_body}")
            
            # Parse JSON data
            try:
                json_data = json.loads(json_body)
                device_id = json_data.get("device_id")
                device_name = json_data.get("device_name")
                messages = json_data.get("messages", [])
                
                # Fire an event for each message
                for msg in messages:
                    channel = msg.get("channel")
                    channel_name = msg.get("channel_name")
                    msg_type = msg.get("type")
                    msg_sub_type = msg.get("sub_type")
                    
                    event_data = {
                        "device_id": device_id,
                        "device_name": device_name,
                        "message_type": msg_type,
                        "sub_type": msg_sub_type,
                        "localtime": msg.get("localtime"),
                        "channel": channel,
                        "channel_name": channel_name
                    }
                    
                    self.hass.bus.async_fire(f"{DOMAIN}_message_received", event_data)
                    _LOGGER.info(f"Fired event for device {device_id}, channel {channel} ({channel_name}), type={msg_type}, sub_type={msg_sub_type}")
                
                # Send HTTP response
                response = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK"
                writer.write(response.encode())
                await writer.drain()
                
            except json.JSONDecodeError as e:
                _LOGGER.error(f"Failed to parse JSON data: {e}")
                # Send HTTP error response
                response = "HTTP/1.1 400 Bad Request\r\nContent-Length: 11\r\n\r\nBad Request"
                writer.write(response.encode())
                await writer.drain()
                
        except Exception as e:
            _LOGGER.error(f"Error handling client: {e}")
        finally:
            writer.close()
            await writer.wait_closed()