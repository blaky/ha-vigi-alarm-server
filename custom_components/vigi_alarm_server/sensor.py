"""Sensor platform for Vigi Alarm Server."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, Event, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_platform(
    hass: HomeAssistant,
    config: dict,
    async_add_entities: AddEntitiesCallback,
    discovery_info=None,
) -> None:
    """Set up Vigi Alarm Server sensors from YAML configuration."""
    coordinator = VigiAlarmCoordinator(hass, async_add_entities)
    
    # Store coordinator in hass.data for access from the server
    hass.data[DOMAIN].setdefault("coordinator", coordinator)
    
    # Listen for events from the HTTP server
    hass.bus.async_listen(f"{DOMAIN}_message_received", coordinator.handle_event)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Vigi Alarm Server sensors."""
    coordinator = VigiAlarmCoordinator(hass, async_add_entities)
    
    # Store coordinator in hass.data for access from the server
    entry_id = config_entry.entry_id
    if entry_id not in hass.data[DOMAIN]:
        hass.data[DOMAIN][entry_id] = {}
    hass.data[DOMAIN][entry_id]["coordinator"] = coordinator
    
    # Listen for events from the HTTP server
    hass.bus.async_listen(f"{DOMAIN}_message_received", coordinator.handle_event)


class VigiAlarmCoordinator:
    """Coordinator to manage dynamic sensor creation."""
    
    def __init__(self, hass: HomeAssistant, async_add_entities: AddEntitiesCallback):
        self.hass = hass
        self.async_add_entities = async_add_entities
        self.sensors: dict[str, VigiAlarmSensor] = {}
    
    @callback
    def handle_event(self, event: Event) -> None:
        """Handle incoming alarm events and create sensors dynamically."""
        data = event.data
        base_device_id = data.get("device_id")
        channel = data.get("channel")
        
        # Create unique device ID for this channel (each channel is a separate device)
        device_id = f"{base_device_id}_{channel}"
        
        if device_id not in self.sensors:
            # Create new sensors for this device/channel
            timestamp_sensor = VigiAlarmSensor(
                device_id=device_id,
                device_name=data.get("channel_name", f"Channel {channel}"),
                base_device_name=data.get("device_name", "Unknown Device"),
                channel=channel,
                channel_name=data.get("channel_name", f"Channel {channel}"),
                sensor_id=device_id
            )
            
            type_sensor = VigiAlarmTypeSensor(
                device_id=device_id,
                device_name=data.get("channel_name", f"Channel {channel}"),
                base_device_name=data.get("device_name", "Unknown Device"),
                channel=channel,
                channel_name=data.get("channel_name", f"Channel {channel}"),
                sensor_id=device_id
            )
            
            self.sensors[device_id] = {
                "timestamp": timestamp_sensor,
                "type": type_sensor
            }
            
            self.async_add_entities([timestamp_sensor, type_sensor])
            _LOGGER.info(f"Created new sensors for device {device_id} ({data.get('channel_name')})")
        
        # Update both sensors with new data
        self.sensors[device_id]["timestamp"].update_state(data)
        self.sensors[device_id]["type"].update_state(data)


class VigiAlarmSensor(SensorEntity):
    """Sensor entity for Vigi Alarm events."""
    
    def __init__(
        self,
        device_id: str,
        device_name: str,
        base_device_name: str,
        channel: str,
        channel_name: str,
        sensor_id: str,
    ):
        """Initialize the sensor."""
        self._device_id = device_id
        self._device_name = device_name
        self._base_device_name = base_device_name
        self._channel = channel
        self._channel_name = channel_name
        self._sensor_id = sensor_id
        
        self._attr_name = f"{channel_name} Last Event"
        self._attr_unique_id = f"{DOMAIN}_{sensor_id}_last_event"
        self._attr_device_class = SensorDeviceClass.TIMESTAMP
        self._attr_icon = "mdi:clock-alert-outline"
        
        # State attributes
        self._attr_native_value = None
        self._message_type = None
        self._sub_type = None
        self._last_update = None
        
    @property
    def device_info(self) -> DeviceInfo:
        """Return device info for this sensor."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_id)},
            name=self._device_name,
            manufacturer="TP-Link",
            model=f"VIGI Camera ({self._base_device_name})",
            sw_version="1.0",
        )
    
    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        return {
            "device_id": self._device_id,
            "channel": self._channel,
            "channel_name": self._channel_name,
            "message_type": self._message_type,
            "sub_type": self._sub_type,
            "last_update": self._last_update,
        }
    
    @callback
    def update_state(self, event_data: dict[str, Any]) -> None:
        """Update sensor state with new event data."""
        self._last_update = datetime.now().isoformat()
        self._message_type = event_data.get("message_type")
        self._sub_type = event_data.get("sub_type")
        
        # Set the sensor value to the localtime from the event
        localtime = event_data.get("localtime")
        if localtime:
            try:
                # Convert to datetime object for proper timestamp sensor
                dt = datetime.strptime(localtime, "%Y-%m-%d %H:%M:%S")
                # Make datetime timezone-aware using the Home Assistant timezone
                self._attr_native_value = dt_util.as_local(dt)
            except ValueError:
                # Fallback to current time if parsing fails
                self._attr_native_value = dt_util.now()
        else:
            self._attr_native_value = dt_util.now()
        
        # Trigger state update
        self.async_write_ha_state()
        
        _LOGGER.debug(f"Updated sensor {self._attr_unique_id} with new event data")


class VigiAlarmTypeSensor(SensorEntity):
    """Sensor to show the type of the last alarm."""
    
    def __init__(
        self,
        device_id: str,
        device_name: str,
        base_device_name: str,
        channel: str,
        channel_name: str,
        sensor_id: str,
    ):
        """Initialize the sensor."""
        self._device_id = device_id
        self._device_name = device_name
        self._base_device_name = base_device_name
        self._channel = channel
        self._channel_name = channel_name
        self._sensor_id = sensor_id
        
        self._attr_name = f"{channel_name} Event Type"
        self._attr_unique_id = f"{DOMAIN}_{sensor_id}_event_type"
        self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_icon = "mdi:shield-alert-outline"
        
        # State attributes
        self._attr_native_value = "Unknown"
        self._message_type = None
        self._sub_type = None
        
    @property
    def device_info(self) -> DeviceInfo:
        """Return device info for this sensor."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_id)},
            name=self._device_name,
            manufacturer="TP-Link",
            model=f"VIGI Camera ({self._base_device_name})",
            sw_version="1.0",
        )
    
    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        return {
            "message_type": self._message_type,
            "sub_type": self._sub_type,
        }
    
    @callback
    def update_state(self, event_data: dict[str, Any]) -> None:
        """Update sensor state with new event data."""
        self._message_type = event_data.get("message_type")
        self._sub_type = event_data.get("sub_type")
        
        # Log the actual received values for debugging
        _LOGGER.info(f"Received message_type: {self._message_type} (type: {type(self._message_type).__name__}), sub_type: {self._sub_type} (type: {type(self._sub_type).__name__})")
        
        # Map message types to human-readable names
        # Note: message_type might be a string, so we need to handle both int and string keys
        type_mapping = {
            1: "Motion Detection",
            "1": "Motion Detection",
            2: "Intrusion Detection",
            "2": "Intrusion Detection",
            3: "Line Crossing",
            "3": "Line Crossing",
            4: "Area Intrusion",
            "4": "Area Intrusion",
            5: "Loitering Detection",
            "5": "Loitering Detection",
            # Add more mappings as needed
        }
        
        # Handle None or unknown types gracefully
        if self._message_type is None:
            self._attr_native_value = "Unknown"
        else:
            self._attr_native_value = type_mapping.get(self._message_type, f"Type {self._message_type}")
        
        # Trigger state update
        self.async_write_ha_state()