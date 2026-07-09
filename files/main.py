"""
main.py
=======
Entry point for AURA AI Voice Assistant.

Run with:
    python main.py
"""

from __future__ import annotations

import sys
import traceback

from gui import AuraApp


def main() -> None:
    try:
        app = AuraApp()
        app.mainloop()
    except Exception as exc:  # pragma: no cover - top-level safety net
        print("AURA AI encountered a fatal error and had to close.")
        print(f"Details: {exc}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
