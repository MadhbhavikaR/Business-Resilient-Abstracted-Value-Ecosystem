"""Use cases showcased by the inter-extension communication demo screen."""

from __future__ import annotations

from brave_examples.usecases.usecase_descriptor import UseCaseDescriptor

_BASIC_PATH_BSML = '<input id="shared-file-name" name="shared_file_name" required />'
_PATTERN_PATH_BSML = (
    '<input id="shared-file-name" name="shared_file_name" pattern="^[A-Za-z0-9_-]+\\.json$" required />'
)
_LENGTH_NOTE_BSML = '<input id="shared-note" name="shared_note" minlength="3" maxlength="40" required />'
_CHOICE_BSML = (
    '<dropdown id="shared-mode" name="shared_mode" required>'
    '<dropdown-option value="read">Read shared file</dropdown-option>'
    '<dropdown-option value="write">Write shared file</dropdown-option>'
    "</dropdown>"
)

_TCSS = "#shared-file-name { border: round $primary; }"
_PYTHON = (
    "from brave_examples.usecases.usecase_descriptor import UseCaseDescriptor\n\n"
    "UseCaseDescriptor(key='pattern', title='Pattern check', bsml=PATTERN_BSML, ...)"
)


class InterDemoUseCaseCatalog:
    """Provides the use cases that the inter-extension demo renders as an accordion."""

    def usecases(self) -> list[UseCaseDescriptor]:
        """Return the demo use cases in display order."""
        return [
            UseCaseDescriptor(
                key="required-field",
                title="Required field",
                description="Leave the file name empty and validate to see the required message.",
                bsml=_BASIC_PATH_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="Validate the form with an empty field.",
            ),
            UseCaseDescriptor(
                key="pattern-check",
                title="Pattern check",
                description="File names must match ^[A-Za-z0-9_-]+\\.json$.",
                bsml=_PATTERN_PATH_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="Type notes.txt, then validate to see the pattern message.",
            ),
            UseCaseDescriptor(
                key="length-check",
                title="Length limits",
                description="Notes need 3 to 40 characters.",
                bsml=_LENGTH_NOTE_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="Type a note shorter than 3 characters, then validate.",
            ),
            UseCaseDescriptor(
                key="choice-list",
                title="Required choice",
                description="Pick an action. The choice is required.",
                bsml=_CHOICE_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="Clear the choice, then validate to see the required message.",
            ),
        ]
