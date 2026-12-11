"""Frozen Windows entry point for the Rabu desktop companion."""

from rabu.desktop.window import launch_desktop

if __name__ == "__main__":
    raise SystemExit(launch_desktop())
