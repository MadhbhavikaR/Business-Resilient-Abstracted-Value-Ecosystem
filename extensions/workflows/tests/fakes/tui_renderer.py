from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionResponse


class TuiRenderer:
    def render(self, request: InteractionRequest) -> InteractionResponse:
        return InteractionResponse(value="from-tui", cancelled=False)
