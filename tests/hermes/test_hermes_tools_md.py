"""Pin hermes-tools.md to the real Hermes delegate_task schema (issue #2157).

The model-facing delegate_task schema takes tasks=[{goal, context, ...}];
there is no model-facing `toolsets` argument (tools/delegate_tool.py: "there
is no model-facing toolsets argument") and no `role` argument. Teaching the
fake signature makes Hermes sessions emit invalid tool calls. Skill lookups
must also use the qualified `superpowers:<name>` form the plugin registers.
"""
import os
import re

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
_TOOLS_MD = os.path.join(
    _ROOT, "skills", "using-superpowers", "references", "hermes-tools.md"
)


def _text():
    with open(_TOOLS_MD, encoding="utf-8") as f:
        return f.read()


def test_no_fabricated_delegate_task_args():
    text = _text()
    assert "toolsets=" not in text, (
        "hermes-tools.md teaches a model-facing toolsets argument that "
        "delegate_task does not accept"
    )
    assert not re.search(r"\brole=", text), (
        "hermes-tools.md teaches a role= argument that the model-facing "
        "delegate_task schema does not expose"
    )


def test_teaches_tasks_array_form():
    text = _text()
    assert re.search(r"delegate_task\(\s*tasks=", text), (
        "hermes-tools.md must show the tasks=[{goal, context}] spawn form"
    )
    # The rejected top-level form must not sneak back in anywhere.
    assert not re.search(r"delegate_task\(\s*goal=", text), (
        "hermes-tools.md must not teach the top-level delegate_task(goal=...) "
        "form; the model-facing schema spawns via tasks=[{goal, context}]"
    )


def test_skill_invocations_are_qualified():
    text = _text()
    # Every skill_view("...") example must carry the superpowers: namespace.
    unqualified = [
        m.group(1)
        for m in re.finditer(r'skill_view\(\s*["\']([^"\']+)["\']', text)
        if not m.group(1).startswith("superpowers:")
    ]
    assert not unqualified, (
        f"skill_view examples must use the qualified superpowers:<name> form: {unqualified}"
    )
    # And at least one qualified example must exist, so deleting all
    # skill_view examples cannot silently pass the absence check above.
    assert re.search(r'skill_view\(\s*["\']superpowers:[^"\']+["\']', text), (
        "hermes-tools.md must contain at least one qualified skill_view example"
    )


def test_no_hardcoded_hermes_home_paths():
    # Hermes home is HERMES_HOME, ~/.hermes, or %LOCALAPPDATA%\hermes on
    # Windows; hardcoded paths break non-default installs (issue #2157).
    text = _text()
    assert "~/.hermes/SOUL.md" not in text, (
        "SOUL.md location must be described via HERMES_HOME, not hardcoded"
    )
    assert "~/.hermes/plugins/" not in text, (
        "the SKILL.md fallback must point at the skills directory the "
        "bootstrap prints, not a hardcoded plugin path"
    )
    assert "HERMES_HOME" in text


def test_task_tracking_uses_current_tool_name():
    # Hermes renamed `todo` to `todo_list` (legacy alias still resolves, but
    # the advertised name should match the current schema).
    text = _text()
    assert "`todo_list`" in text
    assert "`todo` tool" not in text
