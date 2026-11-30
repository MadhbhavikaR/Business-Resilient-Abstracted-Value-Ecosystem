from __future__ import annotations

from doubles.extensions.canvas import Canvas
from doubles.extensions.capabilities import Capabilities
from doubles.extensions.commands import Commands
from doubles.extensions.notifications import Notifications
from doubles.extensions.runtime import Runtime
from doubles.extensions.state import State
from doubles.extensions.status import Status


class TuiSdk:
    def __init__(self, commands: Commands) -> None:
        self.commands = commands
        self.runtime = Runtime()
        self.status = Status()
        self.notifications = Notifications()
        self.state = State()
        self.capabilities = Capabilities()
        self.canvas = Canvas()
