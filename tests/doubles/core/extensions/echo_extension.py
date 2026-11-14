from brave.core.extensions import ExtensionContract


class EchoExtension(ExtensionContract):
    def __init__(self, calls):
        super().__init__(
            "echo",
            capabilities=["echo.run"],
            input_types=("job.request",),
            output_types=("job.result",),
        )
        self.calls = calls

    def on_initialize(self, config=None):
        self.calls.append(("initialize", config))

    def on_activate(self):
        self.calls.append(("activate", None))

    def on_stop(self):
        self.calls.append(("stop", None))
