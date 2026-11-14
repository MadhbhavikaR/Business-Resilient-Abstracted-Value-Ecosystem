class FoundResolver:
    def resolve(self, executable: str) -> str:
        return f"/usr/local/bin/{executable}"
