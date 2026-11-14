class _StoreStub:
    def __init__(self, items: list[dict[str, object]]) -> None:
        self._items = items
        self.marked_read: list[str] = []

    def list_items(self) -> list[dict[str, object]]:
        return list(self._items)

    def mark_read(self, item_id: str) -> None:
        self.marked_read.append(item_id)
        for item in self._items:
            if str(item["id"]) == item_id:
                item["read"] = True
