# MRCL700

Python control library for the [Microqubic MRCL700 3D Imager Pro](https://www.microqubic.com/products).

## Features

The MRCL700 is a precision 3D imaging microscope with:

- 8MP, USB 3.0 camera (4K, 1/2 inch sensor)
- Motorized X-Y-Rotation stage with position feedback
- Motorized focus and zoom with position feedback
- 180/360° dual-axis tilting with position feedback
- Three LED matrix sources for multiple imaging modes
- Bluetooth communication

## Installation

```bash
uv sync
```

## Usage

### Interactive Terminal

```bash
uv run terminal
```

Or specify a custom port:

```bash
uv run terminal -p /dev/tty.usbserial-530
```

### Python API

```python
from mrcl700 import MRCL700

# Connect to the microscope
scope = MRCL700("/dev/tty.usbserial-530")

# Get status of all axes
status = scope.get_all_status()

# Move X axis to 50mm at 50% speed
scope.linear_move_absolute("X", 50, 50.0)

# Turn on curved illumination at 75% intensity
scope.light_on("a")
scope.light_intensity("a", 75)

# Home all axes
scope.home_all()

# Emergency stop
scope.emergency_stop()

# Close connection
scope.close()
```

### Axes

| Axis | Type | Description |
|------|------|-------------|
| X, Y | Linear | Stage position |
| Z | Linear | Focus |
| C | Linear | Condenser |
| R | Rotary | Rotation stage |
| A, B | Tilt | Dual-axis tilt (±90°) |
| a | Illumination | Curved LED matrix (160 LEDs) |
| b | Illumination | Spot LED |
| c | Illumination | Ring LED (8 LEDs) |

## Protocol

- Baud rate: 57600
- Commands: `$<axis><action>[,params]`
- Line ending: CRLF (`\r\n`)

## License

MIT

