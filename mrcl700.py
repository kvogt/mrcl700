"""
MRCL700 3D Imager Pro - Serial API

Control library for the Microqubic MRCL700 3D Imager Pro microscope.
https://www.microqubic.com/products

Protocol:
- Commands: $<axis><action>[,params]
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
        parts = response.split(":")[1]
        type_and_limit = parts.split(",")[0]
        limit = int(type_and_limit[1:])
        values = parts.split(",")[1:]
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
    """Status for rotary actuator (R)"""
    axis: str
    limit: int
    angle_deg: float
    steps: int
    flag: int
    raw: str

    @classmethod
    def parse(cls, axis: str, response: str) -> "RotaryStatus":
        # Format: R:R360,-2.8,-72,0
        parts = response.split(":")[1]
        type_and_limit = parts.split(",")[0]
        limit = int(type_and_limit[1:])
        values = parts.split(",")[1:]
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
        parts = response.split(":")[1]
        values = parts.split(",")
        return cls(
            axis=axis,
            type_code=values[0],
            on=values[1] == "1",
            intensity=int(values[2]),
            extra=int(values[3]) if len(values) > 3 else None,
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
        parts = response.split(":")[1]
        values = parts.split(",")
        return cls(
            axis=axis,
            type_code=values[0],
            angle_deg=float(values[1]),
            raw=response
        )


class MRCL700:
    """High-level API for Microqubic MRCL700 3D Imager Pro control."""
    
    LINEAR_AXES = ['X', 'Y', 'Z', 'C']
    ROTARY_AXES = ['R']
    TILT_AXES = ['A', 'B']
    ILLUMINATION_AXES = ['a', 'b', 'c']
    
    def __init__(self, port: str, baud_rate: int = BAUD_RATE, debug_callback: Optional[Callable[[str], None]] = None):
        self.port = port
        self.baud_rate = baud_rate
        self.debug = debug_callback or (lambda x: None)
        self.ser = serial.Serial(port, baud_rate, timeout=TIMEOUT)
        time.sleep(0.1)
        self.ser.reset_input_buffer()
    
    def close(self):
        self.ser.close()
    
    def _send(self, cmd: str) -> str:
        """Send command and return response (excluding echo)."""
        self.debug(f"TX: {cmd}")
        self.ser.write(f"{cmd}\r\n".encode())
        time.sleep(0.05)
        
        # Status commands (action 6) return echo + status line
        is_status = self._is_status_command(cmd)
        expected_lines = 2 if is_status else 1
        
        response_lines = []
        for _ in range(expected_lines):
            line = self.ser.readline()
            if not line:
                break
            decoded = line.decode(errors="replace").rstrip()
            self.debug(f"RX: {decoded}")
            if decoded != cmd:
                response_lines.append(decoded)
        
        return "\n".join(response_lines)
    
    def _is_status_command(self, cmd: str) -> bool:
        if not cmd.startswith("$") or len(cmd) < 3:
            return False
        action = ""
        for c in cmd[2:]:
            if c.isdigit():
                action += c
            else:
                break
        return action == "6"
    
    # ── Global Commands ──────────────────────────────────────────────────────
    
    def emergency_stop(self) -> str:
        return self._send("$*0")
    
    def set_status_led(self, intensity: int) -> str:
        """Set status LED intensity (0-100%)."""
        return self._send(f"$*8,{intensity}")
    
    def home_all(self) -> str:
        return self._send("$*5")
    
    # ── Linear Actuators (X, Y, Z, C) ────────────────────────────────────────
    
    def linear_stop(self, axis: str) -> str:
        return self._send(f"${axis}0")
    
    def linear_move(self, axis: str, speed: int) -> str:
        """Free move at speed (-100 to 100), continuous until stopped."""
        return self._send(f"${axis}1,{speed}")
    
    def linear_move_relative(self, axis: str, speed: int, distance_mm: float) -> str:
        return self._send(f"${axis}2,{speed},{distance_mm}")
    
    def linear_move_absolute(self, axis: str, speed: int, position_mm: float) -> str:
        return self._send(f"${axis}3,{speed},{position_mm}")
    
    def linear_move_steps(self, axis: str, speed: int, steps: int) -> str:
        return self._send(f"${axis}4,{speed},{steps}")
    
    def linear_home(self, axis: str) -> str:
        return self._send(f"${axis}5")
    
    def linear_status(self, axis: str) -> LinearStatus:
        return LinearStatus.parse(axis, self._send(f"${axis}6"))
    
    # ── Rotary Actuator (R) ──────────────────────────────────────────────────
    
    def rotary_stop(self, axis: str = 'R') -> str:
        return self._send(f"${axis}0")
    
    def rotary_move(self, axis: str, speed: int) -> str:
        """Free move at speed, continuous until stopped."""
        return self._send(f"${axis}1,{speed}")
    
    def rotary_move_relative(self, axis: str, speed: int, angle_deg: float) -> str:
        return self._send(f"${axis}2,{speed},{angle_deg}")
    
    def rotary_move_absolute(self, axis: str, speed: int, angle_deg: float) -> str:
        return self._send(f"${axis}3,{speed},{angle_deg}")
    
    def rotary_home(self, axis: str = 'R') -> str:
        return self._send(f"${axis}5")
    
    def rotary_status(self, axis: str = 'R') -> RotaryStatus:
        return RotaryStatus.parse(axis, self._send(f"${axis}6"))
    
    # ── Tilt Actuators (A, B) ────────────────────────────────────────────────
    
    def tilt_stop(self, axis: str) -> str:
        return self._send(f"${axis}0")
    
    def tilt_move(self, axis: str, speed: int) -> str:
        """Free move at speed, continuous until stopped."""
        return self._send(f"${axis}1,{speed}")
    
    def tilt_move_relative(self, axis: str, speed: int, angle_deg: float) -> str:
        return self._send(f"${axis}2,{speed},{angle_deg}")
    
    def tilt_move_absolute(self, axis: str, speed: int, angle_deg: float) -> str:
        return self._send(f"${axis}3,{speed},{angle_deg}")
    
    def tilt_home(self, axis: str) -> str:
        return self._send(f"${axis}5")
    
    def tilt_status(self, axis: str) -> TiltStatus:
        return TiltStatus.parse(axis, self._send(f"${axis}6"))
    
    # ── Illumination (a=curved, b=spot, c=ring) ──────────────────────────────
    
    def light_off(self, axis: str) -> str:
        return self._send(f"${axis}0")
    
    def light_on(self, axis: str) -> str:
        return self._send(f"${axis}1")
    
    def light_intensity(self, axis: str, intensity: int) -> str:
        """Set intensity (0-100%)."""
        return self._send(f"${axis}2,{intensity}")
    
    def light_column(self, axis: str, column: int, on: bool) -> str:
        """Toggle individual column (curved illumination 'a')."""
        return self._send(f"${axis}3,{column},{1 if on else 0}")
    
    def light_led(self, axis: str, led: int, on: bool) -> str:
        """Toggle individual LED (ring illumination 'c')."""
        return self._send(f"${axis}3,{led},{1 if on else 0}")
    
    def light_reset_full(self, axis: str) -> str:
        """Reset all LEDs/columns to full."""
        return self._send(f"${axis}4")
    
    def light_reset_zero(self, axis: str) -> str:
        """Reset all LEDs/columns to zero."""
        return self._send(f"${axis}5")
    
    def light_status(self, axis: str) -> IlluminationStatus:
        return IlluminationStatus.parse(axis, self._send(f"${axis}6"))
    
    def light_colors_off(self, axis: str = 'c') -> str:
        """Turn off all colors (ring illumination)."""
        return self._send(f"${axis}7")
    
    def light_colors_on(self, axis: str = 'c') -> str:
        """Turn on all colors (ring illumination)."""
        return self._send(f"${axis}8")
    
    # ── Convenience ──────────────────────────────────────────────────────────
    
    def get_all_status(self) -> dict:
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
        return self.emergency_stop()
