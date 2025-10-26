# TP-Link Vigi Alarm Server for Home Assistant

This integration sets up an HTTP server to receive alarm events from TP-Link Vigi cameras and creates dynamic sensors in Home Assistant.

## Installation

1. Copy the `custom_components/vigi_alarm_server` folder to your Home Assistant `custom_components` directory.

2. Restart Home Assistant.

3. Add the integration via the Home Assistant UI:
   - Go to **Settings** → **Devices & Services**
   - Click **Add Integration**
   - Search for "TP-Link Vigi Alarm Server"
   - Follow the configuration flow

## Configuration

### Via UI (Recommended)

When adding the integration through the UI, you can configure:

- **Server Port**: The port number the HTTP server will listen on (default: 8888)

You can add multiple instances of the integration with different ports if needed.

### Via YAML (Legacy)

You can still use YAML configuration (uses default port 8888):

```yaml
# TP-Link Vigi Alarm Server
vigi_alarm_server:
```

**Note**: UI configuration is recommended as it provides more flexibility.

## Changing Configuration

To change the server port after setup:

1. Go to **Settings** → **Devices & Services**
2. Find "TP-Link Vigi Alarm Server" 
3. Click the three dots menu and select **Configure**
4. Update the port number
5. The server will automatically restart with the new configuration

## Usage

1. Configure your TP-Link Vigi cameras to send alarm notifications to your Home Assistant server on the configured port (default: 8888).
   
2. The integration will automatically create sensors for each camera channel that sends events.

3. Each device will have two sensors:
   - **Last Event**: Shows the timestamp of the last alarm event
   - **Event Type**: Shows the type of the last alarm (Motion Detection, Intrusion Detection, etc.)

### Multiple Instances

You can run multiple instances of the server on different ports. This is useful if you want to:
- Separate cameras by location or network
- Use different ports for different camera groups
- Test configurations without disrupting the main setup

To add another instance:
1. Go to **Settings** → **Devices & Services**
2. Click **Add Integration** 
3. Search for "TP-Link Vigi Alarm Server"
4. Configure with a different port number

## Sensors Created

For each camera channel that sends events, the integration creates:

- `sensor.{channel_name}_last_event` - Timestamp sensor showing when the last event occurred
- `sensor.{channel_name}_event_type` - Shows the type of alarm event

## Events

The integration fires Home Assistant events for each received alarm:

Event: `vigi_alarm_server_message_received`

Event data includes:
- `device_id`: Camera device ID
- `device_name`: Camera device name  
- `channel`: Camera channel number
- `channel_name`: Camera channel name
- `message_type`: Numeric message type
- `sub_type`: Numeric sub type
- `localtime`: Timestamp from camera

## Troubleshooting

- Check Home Assistant logs for any error messages
- Ensure port 8888 is not blocked by firewall
- Verify camera configuration to send notifications to the correct IP and port
