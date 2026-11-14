from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionResponse


class FakeRenderer:
    def __init__(self) -> None:
        self.seen: list[InteractionRequest] = []

    def render(self, request: InteractionRequest) -> InteractionResponse:
        self.seen.append(request)
        return InteractionResponse(value="ok", cancelled=False)
