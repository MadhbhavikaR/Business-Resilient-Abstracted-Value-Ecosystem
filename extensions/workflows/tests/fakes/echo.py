class Echo:
    def shout(self, text: str) -> dict:
        return {"text": text.upper()}

    def _hidden(self) -> dict:
        return {}
