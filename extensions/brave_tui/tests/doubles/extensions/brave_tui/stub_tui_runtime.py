class _StubTuiRuntime:
    created: list["_StubTuiRuntime"] = []

    def __init__(
        self,
        config: dict[str, object],
        *,
        extension_root: object | None = None,
    ) -> None:
        self.config = config
        self.constructor_extension_root = extension_root
        self.bound_services: list[object] = []
        self.general_configs: list[object] = []
        self.extension_roots: list[object] = []
        _StubTuiRuntime.created.append(self)

    def bind_services(self, services: object) -> None:
        self.bound_services.append(services)

    def set_general_config(self, config_section: object) -> None:
        self.general_configs.append(config_section)

    def set_extension_root(self, root: object) -> None:
        self.extension_roots.append(root)
