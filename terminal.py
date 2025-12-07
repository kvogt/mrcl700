#!/usr/bin/env python3
"""
MRCL700 Interactive Terminal

A command-line interface for controlling the Microqubic MRCL700 3D Imager Pro.
Shows raw bytes sent/received for debugging.

https://www.microqubic.com/products
"""

import argparse
from mrcl700 import MRCL700

DEFAULT_PORT = "/dev/tty.usbserial-530"
DEFAULT_BAUD = 57600

# ANSI colors
GRAY = "\033[90m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RED = "\033[91m"
RESET = "\033[0m"


def debug_print(msg: str):
    """Print raw bytes in gray"""
    print(f"{GRAY}{msg}{RESET}")


def print_success(msg: str = "OK"):
    """Print success message"""
    print(f"{GREEN}✓ {msg}{RESET}")


def print_error(msg: str):
    """Print error message"""
    print(f"{RED}✗ {msg}{RESET}")


def print_status(status):
    """Pretty print a status object"""
    print(f"{CYAN}  {status}{RESET}")


def print_help():
    print(f"""
{YELLOW}╔══════════════════════════════════════════════════════════════════════╗
║                     MRCL700 CONTROL TERMINAL                          ║
╚══════════════════════════════════════════════════════════════════════╝{RESET}

{CYAN}STATUS COMMANDS:{RESET}
  status              Show all axis positions
  status <axis>       Show specific axis (X/Y/Z/C/R/A/B/a/b/c)

{CYAN}MOTION COMMANDS:{RESET}
  stop                Emergency stop all
  stop <axis>         Stop specific axis
  home                Home all axes
  home <axis>         Home specific axis
  
  move <axis> <speed>                  Free move at speed (-100 to 100)
  move <axis> <speed> <distance>       Relative move (mm or degrees)
  goto <axis> <speed> <position>       Absolute move (mm or degrees)

{CYAN}ILLUMINATION COMMANDS:{RESET}
  light <a/b/c> on                     Turn on light
  light <a/b/c> off                    Turn off light
  light <a/b/c> <intensity>            Set intensity (0-100)
  
{CYAN}OTHER:{RESET}
  raw <command>       Send raw command (e.g., raw $X6)
  help                Show this help
  quit                Exit

{CYAN}AXES:{RESET}
  X, Y, Z, C  - Linear actuators (stage, condenser)
  R           - Rotation stage
  A, B        - Tilt actuators
  a           - Curved illumination
  b           - Spot illumination
  c           - Ring/coaxial illumination
""")


def parse_command(line: str) -> tuple:
    """Parse a command line into (command, args)"""
    parts = line.strip().split()
    if not parts:
        return None, []
    return parts[0].lower(), parts[1:]


def main():
    parser = argparse.ArgumentParser(description="MRCL700 Interactive Terminal")
    parser.add_argument("-p", "--port", default=DEFAULT_PORT,
                        help=f"Serial port (default: {DEFAULT_PORT})")
    parser.add_argument("-b", "--baud", type=int, default=DEFAULT_BAUD,
                        help=f"Baud rate (default: {DEFAULT_BAUD})")
    args = parser.parse_args()
    
    print(f"\n{YELLOW}Connecting to MRCL700 on {args.port}...{RESET}")
    
    try:
        scope = MRCL700(args.port, args.baud, debug_callback=debug_print)
    except Exception as e:
        print_error(f"Failed to connect: {e}")
        return
    
    print_success(f"Connected at {args.baud} baud")
    print(f"Type {CYAN}help{RESET} for commands, {CYAN}quit{RESET} to exit.\n")
    
    try:
        while True:
            try:
                line = input(f"{YELLOW}>{RESET} ")
            except EOFError:
                break
            
            cmd, args = parse_command(line)
            if cmd is None:
                continue
            
            try:
                # ─────────────────────────────────────────────────────────────
                # QUIT
                # ─────────────────────────────────────────────────────────────
                if cmd in ("quit", "exit", "q"):
                    break
                
                # ─────────────────────────────────────────────────────────────
                # HELP
                # ─────────────────────────────────────────────────────────────
                elif cmd == "help":
                    print_help()
                
                # ─────────────────────────────────────────────────────────────
                # STATUS
                # ─────────────────────────────────────────────────────────────
                elif cmd == "status":
                    if args:
                        axis = args[0]
                        if axis in scope.LINEAR_AXES:
                            s = scope.linear_status(axis)
                            print_success(f"{axis}: {s.position_mm:.2f}mm (steps: {s.steps})")
                        elif axis in scope.ROTARY_AXES:
                            s = scope.rotary_status(axis)
                            print_success(f"{axis}: {s.angle_deg:.2f}° (steps: {s.steps})")
                        elif axis in scope.TILT_AXES:
                            s = scope.tilt_status(axis)
                            print_success(f"{axis}: {s.angle_deg:.2f}°")
                        elif axis in scope.ILLUMINATION_AXES:
                            s = scope.light_status(axis)
                            state = "ON" if s.on else "OFF"
                            print_success(f"{axis}: {state}, intensity: {s.intensity}%")
                        else:
                            print_error(f"Unknown axis: {axis}")
                    else:
                        # All status
                        print(f"\n{CYAN}Linear Actuators:{RESET}")
                        for axis in scope.LINEAR_AXES:
                            try:
                                s = scope.linear_status(axis)
                                print(f"  {axis}: {s.position_mm:8.2f} mm  ({s.steps} steps)")
                            except Exception as e:
                                print(f"  {axis}: {RED}error{RESET}")
                        
                        print(f"\n{CYAN}Rotary Actuator:{RESET}")
                        for axis in scope.ROTARY_AXES:
                            try:
                                s = scope.rotary_status(axis)
                                print(f"  {axis}: {s.angle_deg:8.2f}°   ({s.steps} steps)")
                            except Exception as e:
                                print(f"  {axis}: {RED}error{RESET}")
                        
                        print(f"\n{CYAN}Tilt Actuators:{RESET}")
                        for axis in scope.TILT_AXES:
                            try:
                                s = scope.tilt_status(axis)
                                print(f"  {axis}: {s.angle_deg:8.2f}°")
                            except Exception as e:
                                print(f"  {axis}: {RED}error{RESET}")
                        
                        print(f"\n{CYAN}Illumination:{RESET}")
                        for axis in scope.ILLUMINATION_AXES:
                            try:
                                s = scope.light_status(axis)
                                state = "ON " if s.on else "OFF"
                                print(f"  {axis}: {state}  intensity: {s.intensity}%")
                            except Exception as e:
                                print(f"  {axis}: {RED}error{RESET}")
                        print()
                
                # ─────────────────────────────────────────────────────────────
                # STOP
                # ─────────────────────────────────────────────────────────────
                elif cmd == "stop":
                    if args:
                        axis = args[0]
                        if axis in scope.LINEAR_AXES:
                            scope.linear_stop(axis)
                        elif axis in scope.ROTARY_AXES:
                            scope.rotary_stop(axis)
                        elif axis in scope.TILT_AXES:
                            scope.tilt_stop(axis)
                        print_success(f"Stopped {axis}")
                    else:
                        scope.emergency_stop()
                        print_success("Emergency stop!")
                
                # ─────────────────────────────────────────────────────────────
                # HOME
                # ─────────────────────────────────────────────────────────────
                elif cmd == "home":
                    if args:
                        axis = args[0]
                        if axis in scope.LINEAR_AXES:
                            scope.linear_home(axis)
                        elif axis in scope.ROTARY_AXES:
                            scope.rotary_home(axis)
                        elif axis in scope.TILT_AXES:
                            scope.tilt_home(axis)
                        print_success(f"Homing {axis}...")
                    else:
                        scope.home_all()
                        print_success("Homing all axes...")
                
                # ─────────────────────────────────────────────────────────────
                # MOVE (free or relative)
                # ─────────────────────────────────────────────────────────────
                elif cmd == "move":
                    if len(args) < 2:
                        print_error("Usage: move <axis> <speed> [distance]")
                        continue
                    axis = args[0]
                    speed = int(args[1])
                    
                    if len(args) >= 3:
                        # Relative move
                        distance = float(args[2])
                        if axis in scope.LINEAR_AXES:
                            scope.linear_move_relative(axis, speed, distance)
                            print_success(f"Moving {axis} by {distance}mm at {speed}%")
                        elif axis in scope.ROTARY_AXES:
                            scope.rotary_move_relative(axis, speed, distance)
                            print_success(f"Rotating {axis} by {distance}° at {speed}%")
                        elif axis in scope.TILT_AXES:
                            scope.tilt_move_relative(axis, speed, distance)
                            print_success(f"Tilting {axis} by {distance}° at {speed}%")
                    else:
                        # Free move
                        if axis in scope.LINEAR_AXES:
                            scope.linear_move(axis, speed)
                            print_success(f"Moving {axis} at {speed}% (use 'stop {axis}' to halt)")
                        elif axis in scope.ROTARY_AXES:
                            scope.rotary_move(axis, speed)
                            print_success(f"Rotating {axis} at {speed}%")
                        elif axis in scope.TILT_AXES:
                            scope.tilt_move(axis, speed)
                            print_success(f"Tilting {axis} at {speed}%")
                
                # ─────────────────────────────────────────────────────────────
                # GOTO (absolute)
                # ─────────────────────────────────────────────────────────────
                elif cmd == "goto":
                    if len(args) < 3:
                        print_error("Usage: goto <axis> <speed> <position>")
                        continue
                    axis = args[0]
                    speed = int(args[1])
                    position = float(args[2])
                    
                    if axis in scope.LINEAR_AXES:
                        scope.linear_move_absolute(axis, speed, position)
                        print_success(f"Moving {axis} to {position}mm at {speed}%")
                    elif axis in scope.ROTARY_AXES:
                        scope.rotary_move_absolute(axis, speed, position)
                        print_success(f"Rotating {axis} to {position}° at {speed}%")
                    elif axis in scope.TILT_AXES:
                        scope.tilt_move_absolute(axis, speed, position)
                        print_success(f"Tilting {axis} to {position}° at {speed}%")
                
                # ─────────────────────────────────────────────────────────────
                # LIGHT
                # ─────────────────────────────────────────────────────────────
                elif cmd == "light":
                    if len(args) < 2:
                        print_error("Usage: light <a/b/c> <on/off/intensity>")
                        continue
                    axis = args[0]
                    action = args[1]
                    
                    if action == "on":
                        scope.light_on(axis)
                        print_success(f"Light {axis} ON")
                    elif action == "off":
                        scope.light_off(axis)
                        print_success(f"Light {axis} OFF")
                    else:
                        intensity = int(action)
                        scope.light_intensity(axis, intensity)
                        print_success(f"Light {axis} intensity: {intensity}%")
                
                # ─────────────────────────────────────────────────────────────
                # RAW
                # ─────────────────────────────────────────────────────────────
                elif cmd == "raw":
                    if not args:
                        print_error("Usage: raw <command>")
                        continue
                    raw_cmd = " ".join(args)
                    response = scope._send(raw_cmd)
                    if response:
                        print(f"{CYAN}{response}{RESET}")
                    print_success()
                
                # ─────────────────────────────────────────────────────────────
                # UNKNOWN
                # ─────────────────────────────────────────────────────────────
                else:
                    print_error(f"Unknown command: {cmd}. Type 'help' for commands.")
            
            except Exception as e:
                print_error(str(e))
    
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Interrupted{RESET}")
    
    finally:
        scope.close()
        print(f"{GRAY}Connection closed{RESET}")


if __name__ == "__main__":
    main()
