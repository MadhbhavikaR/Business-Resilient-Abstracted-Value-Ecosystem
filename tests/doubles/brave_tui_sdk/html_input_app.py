from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.events.ui_event import UIEvent


class HtmlInputApp(BraveApp):
    markup = """
    <div>
      <p id="term" class="term" hide>Hidden helper text</p>
      <form id="name-form" onsubmit="name.submit" oninvalid="name.invalid">
        <input
          type="text"
          id="name"
          name="name"
          required
          minlength="4"
          maxlength="8"
          size="10"
        />
        <button id="save" type="submit" value="Save"></button>
      </form>
    </div>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)
