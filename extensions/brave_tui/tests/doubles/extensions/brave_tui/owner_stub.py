class _OwnerStub:
    def __init__(self, target) -> None:
        self.target = target
        self.queries: list[str] = []

    def query_one(self, selector, _type):
        self.queries.append(selector)
        return self.target
