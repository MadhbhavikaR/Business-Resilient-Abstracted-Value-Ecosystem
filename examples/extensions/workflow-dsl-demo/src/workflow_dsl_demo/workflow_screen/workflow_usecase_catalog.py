"""Use cases showcased by the workflow DSL demo accordion."""

from __future__ import annotations

from brave_examples.usecases.usecase_descriptor import UseCaseDescriptor

_DEVELOPER_BSML = '<input id="workflow-developer" name="developer" required />'
_WORKFLOW_ID_BSML = '<input id="workflow-id" name="workflow_id" pattern="^[a-z_]+$" required />'
_TRACK_BSML = (
    '<dropdown id="workflow-track" name="track" required>'
    '<dropdown-option value="full">Full</dropdown-option>'
    '<dropdown-option value="ui">UI</dropdown-option>'
    '<dropdown-option value="integration">Integration</dropdown-option>'
    "</dropdown>"
)
_SUMMARY_BSML = '<input id="workflow-summary" name="summary" minlength="10" maxlength="120" required />'

_TCSS = "#workflow-developer { border: round $primary; }"
_PYTHON = (
    "UseCaseDescriptor(key='pattern-check', title='Pattern check', "
    "bsml=WORKFLOW_ID_BSML, tcss=TCSS, python_logic=PYTHON, usage=USAGE)"
)


class WorkflowDemoUseCaseCatalog:
    """Provides the use cases that the workflow demo renders as an accordion."""

    def usecases(self) -> list[UseCaseDescriptor]:
        """Return the demo use cases in display order."""
        return [
            UseCaseDescriptor(
                key="required-text",
                title="Required text",
                description="Developer name is required before a workflow can start.",
                bsml=_DEVELOPER_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="/workflow-dsl-demo:start",
            ),
            UseCaseDescriptor(
                key="pattern-check",
                title="Pattern check",
                description="Workflow ids use lowercase letters and underscores only.",
                bsml=_WORKFLOW_ID_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="/workflow-dsl-demo:dsl sdk-onboarding",
            ),
            UseCaseDescriptor(
                key="choice-list",
                title="Required choice",
                description="Pick the onboarding track. The choice is required.",
                bsml=_TRACK_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="/workflow-dsl-demo:start",
            ),
            UseCaseDescriptor(
                key="length-check",
                title="Length limits",
                description="The summary needs 10 to 120 characters.",
                bsml=_SUMMARY_BSML,
                tcss=_TCSS,
                python_logic=_PYTHON,
                usage="/workflow-dsl-demo:summary",
            ),
        ]
