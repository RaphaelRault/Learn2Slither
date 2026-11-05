"""Navigation events of the graphical interface (no pygame needed here)."""


class Quit(Exception):
    """The user closed the window: stop the program."""


class Back(Exception):
    """The user pressed ESC: go back to the main menu."""
