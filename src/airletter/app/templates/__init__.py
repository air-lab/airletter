"""UI building blocks.

screens/    — full views shown by the main window (inbox, message view,
              settings, account setup, ...). One screen ≈ one route.
components/ — small reusable widgets composed by screens (message row,
              account avatar, search bar, ...).

Each module exposes a Gtk widget subclass. Pair with `.ui` Blueprint /
GtkBuilder files when markup grows past a screen of imperative code.
"""
