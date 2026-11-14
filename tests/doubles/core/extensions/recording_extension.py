from brave.core.extensions import ExtensionContract


class RecordingExtension(ExtensionContract):
    def __init__(self, name="rec", fail_hook=None):
        super().__init__(name)
        self.calls: list[tuple] = []
        self.fail_hook = fail_hook

    def _record(self, hook, *args):
        if self.fail_hook == hook:
            raise RuntimeError(f"{hook} failed")
        self.calls.append((hook,) + args)

    def on_initialize(self, config=None):
        self._record("initialize", config)

    def on_activate(self):
        self._record("activate")

    def on_stop(self):
        self._record("stop")
