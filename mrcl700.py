"""
MRCL700 3D Imager Pro - Serial API

Control library for the Microqubic MRCL700 3D Imager Pro microscope.
https://www.microqubic.com/products

Protocol:
- Commands start with '$', followed by axis ID, then action number, then optional parameters
- Line ending: CRLF (\r\n)
- Device echoes command, then sends response
- Baud rate: 57600
"""

import serial
import time
from dataclasses import dataclass
from typing import Optional, Callable

BAUD_RATE = 57600
TIMEOUT = 0.5


@dataclass
class LinearStatus:
    """Status for linear actuators (X, Y, Z, C)"""
    axis: str
    limit: int
    position_mm: float
    steps: int
    flag: int
    raw: str

    @classmethod
    def parse(cls, axis: str, response: str) -> "LinearStatus":
        # Format: X:L120,45.88,2912,1
        parts = response.split(":")[1]  # L120,45.88,2912,1
        type_and_limit = parts.split(",")[0]  # L120
        limit = int(type_and_limit[1:])  # 120
        values = parts.split(",")[1:]  # [45.88, 2912, 1]
        return cls(
            axis=axis,
            limit=limit,
            position_mm=float(values[0]),
            steps=int(values[1]),
            flag=int(values[2]),
            raw=response
        )


@dataclass
class RotaryStatus:
    """Status for rotary actuators (A, B, R)"""
    axis: str
    limit: int
    angle_deg: float
    steps: int
    flag: int
    raw: str

    @classmethod
    def parse(cls, axis: str, response: str) -> "RotaryStatus":
        # Format: R:R360,-2.8,-72,0
        parts = response.split(":")[1]  # R360,-2.8,-72,0
        type_and_limit = parts.split(",")[0]  # R360
        limit = int(type_and_limit[1:])  # 360
        values = parts.split(",")[1:]  # [-2.8, -72, 0]
        return cls(
            axis=axis,
            limit=limit,
            angle_deg=float(values[0]),
            steps=int(values[1]),
            flag=int(values[2]),
            raw=response
        )


@dataclass
class IlluminationStatus:
    """Status for illumination modules (a, b, c)"""
    axis: str
    type_code: str
    on: bool
    intensity: int
    extra: Optional[int]
    raw: str

    @classmethod
    def parse(cls, axis: str, response: str) -> "IlluminationStatus":
        # Format: a:I160,1,100,1023 or b:I1,0,100
        parts = response.split(":")[1]  # I160,1,100,1023
        values = parts.split(",")
        type_code = values[0]  # I160
        on = values[1] == "1"
        intensity = int(values[2])
        extra = int(values[3]) if len(values) > 3 else None
        return cls(
            axis=axis,
            type_code=type_code,
            on=on,
            intensity=intensity,
            extra=extra,
            raw=response
        )


@dataclass 
class TiltStatus:
    """Status for tilt actuators (A, B)"""
    axis: str
    type_code: str
    angle_deg: float
    raw: str

    @classmethod
    def parse(cls, axis: str, response: str) -> "TiltStatus":
        # Format: A:T700A,0.0 or B:T700B,-0.3
        parts = response.split(":")[1]  # T700A,0.0
        values = parts.split(",")
        return cls(
            axis=axis,
            type_code=values[0],
            angle_deg=float(values[1]),
            raw=response
        )


class MRCL700:
    """
    High-level API for Microqubic MRCL700 3D Imager Pro control.
    
    The MRCL700 features:
    - 8MP, USB 3.0 camera (4K, 1/2 inch sensor)
    - Motorized X-Y-Rotation stage with position feedback
    - Motorized focus and zoom with position feedback
    - 180/360° dual-axis tilting with position feedback
    - Three LED matrix sources for multiple imaging modes
    - Bluetooth communication with smartphone or computer
    """
    
    # Axis groups
    LINEAR_AXES = ['X', 'Y', 'Z', 'C']
    ROTARY_AXES = ['R']
    TILT_AXES = ['A', 'B']
    ILLUMINATION_AXES = ['a', 'b', 'c']
    
    def __init__(self, port: str, baud_rate: int = BAUD_RATE, debug_callback: Optional[Callable[[str], None]] = None):
        """
        Initialize MRCL700 connection.
        
        Args:
            port: Serial port path (e.g., /dev/tty.usbserial-530)
            baud_rate: Baud rate (default: 57600)
            debug_callback: Optional function to receive debug messages (raw bytes)
        """
        self.port = port
        self.baud_rate = baud_rate
        self.debug = debug_callback or (lambda x: None)
        self.ser = serial.Serial(port, baud_rate, timeout=TIMEOUT)
        time.sleep(0.1)
        self.ser.reset_input_buffer()
    
    def close(self):
        """Close the serial connection"""
        self.ser.close()
    
    def _send(self, cmd: str) -> str:
        """Send a command and return the response (excluding echo)"""
        raw_cmd = f"{cmd}\r\n".encode()
        self.debug(f"TX: {cmd}")
        self.ser.write(raw_cmd)
        time.sleep(0.05)  # Give device time to prepare response
        
        # Determine expected response lines based on command
        # Status commands (action 6) return echo + status line
        # All others return just echo
        is_status = self._is_status_command(cmd)
        expected_lines = 2 if is_status else 1
        
        response_lines = []
        for _ in range(expected_lines):
            line = self.ser.readline()
            if not line:
                break
            decoded = line.decode(errors="replace").rstrip()
            self.debug(f"RX: {decoded}")
            # Skip echo
            if decoded == cmd:
                continue
            response_lines.append(decoded)
        
        return "\n".join(response_lines)
    
    def _is_status_command(self, cmd: str) -> bool:
        """Check if command is a status query (action 6)"""
        # Format: $<axis><action> or $<axis><action>,<params>
        # Status is action 6
        if not cmd.startswith("$") or len(cmd) < 3:
            return False
        action_part = cmd[2:]  # Everything after $<axis>
        # Get action number (first digit(s) before comma or end)
        action = ""
        for c in action_part:
            if c.isdigit():
                action += c
            else:
                break
        return action == "6"
    
    # =========================================================================
    # GLOBAL COMMANDS
    # =========================================================================
    
    def emergency_stop(self) -> str:
        """Emergency stop all axes"""
        return self._send("$*0")
    
    def set_status_led(self, intensity: int) -> str:
        """Set status LED intensity (0-100%)"""
        return self._send(f"$*8,{intensity}")
    
    def home_all(self) -> str:
        """Auto home all axes"""
        return self._send("$*5")
    
    # =========================================================================
    # LINEAR ACTUATORS (X, Y, Z, C)
    # =========================================================================
    
    def linear_stop(self, axis: str) -> str:
        """Stop a linear axis"""
        return self._send(f"${axis}0")
    
    def linear_move(self, axis: str, speed: int) -> str:
        """
        Free move at speed (continuous until stopped).
        Speed: -100 to 100 (negative = reverse)
        """
        return self._send(f"${axis}1,{speed}")
    
    def linear_move_relative(self, axis: str, speed: int, distance_mm: float) -> str:
        """Move relative distance at speed"""
        return self._send(f"${axis}2,{speed},{distance_mm}")
    
    def linear_move_absolute(self, axis: str, speed: int, position_mm: float) -> str:
        """Move to absolute position at speed"""
        return self._send(f"${axis}3,{speed},{position_mm}")
    
    def linear_move_steps(self, axis: str, speed: int, steps: int) -> str:
        """Move relative steps at speed"""
        return self._send(f"${axis}4,{speed},{steps}")
    
    def linear_home(self, axis: str) -> str:
        """Auto home a linear axis"""
        return self._send(f"${axis}5")
    
    def linear_status(self, axis: str) -> LinearStatus:
        """Get status of a linear axis"""
        response = self._send(f"${axis}6")
        return LinearStatus.parse(axis, response)
    
    # =========================================================================
    # ROTARY ACTUATOR (R)
    # =========================================================================
    
    def rotary_stop(self, axis: str = 'R') -> str:
        """Stop rotary axis"""
        return self._send(f"${axis}0")
    
    def rotary_move(self, axis: str, speed: int) -> str:
        """Free move at speed (continuous)"""
        return self._send(f"${axis}1,{speed}")
    
    def rotary_move_relative(self, axis: str, speed: int, angle_deg: float) -> str:
        """Move relative angle at speed"""
        return self._send(f"${axis}2,{speed},{angle_deg}")
    
    def rotary_move_absolute(self, axis: str, speed: int, angle_deg: float) -> str:
        """Move to absolute angle at speed"""
        return self._send(f"${axis}3,{speed},{angle_deg}")
    
    def rotary_home(self, axis: str = 'R') -> str:
        """Auto home rotary axis"""
        return self._send(f"${axis}5")
    
    def rotary_status(self, axis: str = 'R') -> RotaryStatus:
        """Get status of rotary axis"""
        response = self._send(f"${axis}6")
        return RotaryStatus.parse(axis, response)
    
    # =========================================================================
    # TILT ACTUATORS (A, B)
    # =========================================================================
    
    def tilt_stop(self, axis: str) -> str:
        """Stop tilt axis"""
        return self._send(f"${axis}0")
    
    def tilt_move(self, axis: str, speed: int) -> str:
        """Free move at speed"""
        return self._send(f"${axis}1,{speed}")
    
    def tilt_move_relative(self, axis: str, speed: int, angle_deg: float) -> str:
        """Move relative angle at speed"""
        return self._send(f"${axis}2,{speed},{angle_deg}")
    
    def tilt_move_absolute(self, axis: str, speed: int, angle_deg: float) -> str:
        """Move to absolute angle at speed"""
        return self._send(f"${axis}3,{speed},{angle_deg}")
    
    def tilt_home(self, axis: str) -> str:
        """Auto home tilt axis"""
        return self._send(f"${axis}5")
    
    def tilt_status(self, axis: str) -> TiltStatus:
        """Get status of tilt axis"""
        response = self._send(f"${axis}6")
        return TiltStatus.parse(axis, response)
    
    # =========================================================================
    # ILLUMINATION (a = curved, b = spot, c = ring/coaxial/close-up)
    # =========================================================================
    
    def light_off(self, axis: str) -> str:
        """Turn off illumination"""
        return self._send(f"${axis}0")
    
    def light_on(self, axis: str) -> str:
        """Turn on illumination"""
        return self._send(f"${axis}1")
    
    def light_intensity(self, axis: str, intensity: int) -> str:
        """Set illumination intensity (0-100%)"""
        return self._send(f"${axis}2,{intensity}")
    
    def light_column(self, axis: str, column: int, on: bool) -> str:
        """Turn on/off individual column (curved illumination 'a')"""
        return self._send(f"${axis}3,{column},{1 if on else 0}")
    
    def light_led(self, axis: str, led: int, on: bool) -> str:
        """Turn on/off individual LED (ring illumination 'c')"""
        return self._send(f"${axis}3,{led},{1 if on else 0}")
    
    def light_reset_full(self, axis: str) -> str:
        """Reset all LEDs/columns to full"""
        return self._send(f"${axis}4")
    
    def light_reset_zero(self, axis: str) -> str:
        """Reset all LEDs/columns to zero"""
        return self._send(f"${axis}5")
    
    def light_status(self, axis: str) -> IlluminationStatus:
        """Get illumination status"""
        response = self._send(f"${axis}6")
        return IlluminationStatus.parse(axis, response)
    
    def light_colors_off(self, axis: str = 'c') -> str:
        """Turn off all colors (ring illumination)"""
        return self._send(f"${axis}7")
    
    def light_colors_on(self, axis: str = 'c') -> str:
        """Turn on all colors (ring illumination)"""
        return self._send(f"${axis}8")
    
    # =========================================================================
    # CONVENIENCE METHODS
    # =========================================================================
    
    def get_all_status(self) -> dict:
        """Get status of all axes"""
        status = {}
        for axis in self.LINEAR_AXES:
            try:
                status[axis] = self.linear_status(axis)
            except:
                status[axis] = None
        for axis in self.ROTARY_AXES:
            try:
                status[axis] = self.rotary_status(axis)
            except:
                status[axis] = None
        for axis in self.TILT_AXES:
            try:
                status[axis] = self.tilt_status(axis)
            except:
                status[axis] = None
        for axis in self.ILLUMINATION_AXES:
            try:
                status[axis] = self.light_status(axis)
            except:
                status[axis] = None
        return status
    
    def stop_all(self) -> str:
        """Stop all motion"""
        return self.emergency_stop()

