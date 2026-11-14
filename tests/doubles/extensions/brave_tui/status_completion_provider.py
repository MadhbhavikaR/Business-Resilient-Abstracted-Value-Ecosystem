from brave_core_sdk import CompletionItem


class StatusCompletionProvider:
    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        if command_token != "/status":
            return ()
        return (CompletionItem(value="--json", description="JSON output"),)
