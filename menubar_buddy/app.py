"""Menubar Buddy -- a single menu-bar process: a status item with settings, plus the
click-through overlay window where the little guy lives. One process, one launch agent.
"""
import rumps

from .config import load_cfg, save_cfg
from .animation import make_overlay

FART = [("Off", 0.0), ("Rare", 0.4), ("Normal", 1.0), ("Often", 2.0)]
RATE = [("Rare", 0.4), ("Normal", 1.0), ("Often", 2.0)]
SPEED = [("Slow", 0.6), ("Normal", 1.0), ("Fast", 1.6)]


class MenubarBuddy(rumps.App):
    def __init__(self):
        super().__init__("\U0001F3C3", quit_button=None)   # runner glyph in the menu bar
        self.cfg = load_cfg()

        self.show_item = rumps.MenuItem("Show Menubar Buddy", callback=self.toggle_show)
        self.show_item.state = 1 if self.cfg.get("enabled", True) else 0

        self.menu = [
            self.show_item,
            None,
            self._radio("Farts", "fart", FART),
            self._radio("Tricks", "trick", RATE),
            self._radio("Vehicles", "vehicle", RATE),
            self._radio("Speed", "speed", SPEED),
            None,
            rumps.MenuItem("About Menubar Buddy", callback=self.about),
            rumps.MenuItem("Quit", callback=self.quit_app),
        ]

        # The overlay shares this exact cfg dict, so menu changes apply instantly.
        self.overlay = make_overlay(self.cfg)

    def _radio(self, title, key, options):
        parent = rumps.MenuItem(title)
        group = []
        for label, value in options:
            it = rumps.MenuItem(label, callback=self._radio_cb(key, value, group))
            it._val = value
            it.state = 1 if value == self.cfg.get(key) else 0
            parent.add(it)
            group.append(it)
        return parent

    def _radio_cb(self, key, value, group):
        def cb(_sender):
            self.cfg[key] = value
            save_cfg(self.cfg)
            for it in group:
                it.state = 1 if getattr(it, "_val", None) == value else 0
        return cb

    def toggle_show(self, sender):
        self.cfg["enabled"] = not self.cfg.get("enabled", True)
        save_cfg(self.cfg)
        sender.state = 1 if self.cfg["enabled"] else 0

    def about(self, _):
        rumps.alert(
            title="Menubar Buddy",
            message="A little stick figure who runs, rides, and farts rainbows across "
                    "your menu bar.\n\nThe stars are farts. Check the menu. MIT licensed. "
                    "Have fun.",
        )

    def quit_app(self, _):
        rumps.quit_application()


def main():
    MenubarBuddy().run()
