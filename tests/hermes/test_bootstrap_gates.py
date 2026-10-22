"""The Hermes bootstrap must carry the code-fix gates overlay.

The plugin's generic TDD/review skills do not mention the Hermes-local gates
(watched red loop, mutation check, OCR coverage counts, independent
fresh-context review, two-round cap), so a Hermes session gets a compact
overlay injected with the bootstrap. These tests pin the overlay file, its
instruction-level substance, its presence in the bootstrap payload, and
graceful degradation when the overlay file is absent (a missing fork-local
overlay must never take the whole plugin down with it).
"""
import importlib
import importlib.util
import os
import shutil
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../.hermes-plugin")
))

REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), "../.."))
GATES_PATH = os.path.join(
    REPO, "skills/using-superpowers/references/hermes-gates.md"
)

# Instruction-level phrases, not just gate names: a stub that keeps the bold
# headings but guts the procedures must go red.
GATE_SUBSTANCE = (
    "watch it fail",             # gate 1 core: watched red, not just "write a test"
    "scratch copy",              # mutation-check procedure
    "explicit verdict",          # gate 3: coverage assertion, not a skim
    "--format json",             # real ocr invocation
    "stop and report",           # two-round escalation
    "never your own session history",  # independent review requirement
    "human partner",             # escalation target (matches plugin skills' idiom)
    "independently review",      # separation applies to review, not red/green
)


def _mock_ctx():
    ctx = MagicMock()
    ctx._hooks = {}
    ctx.register_hook.side_effect = lambda event, fn: ctx._hooks.__setitem__(event, fn)
    return ctx


def _fire_first_turn(hook):
    return hook(
        session_id="s1",
        user_message="hi",
        conversation_history=[],
        is_first_turn=True,
        model="test-model",
        platform="cli",
        parent_session_id="",
    )


def _hook(ctx):
    plugin = importlib.import_module("__init__") if "__init__" not in sys.modules \
        else importlib.reload(sys.modules["__init__"])
    plugin.register(ctx)
    return ctx._hooks["pre_llm_call"]


def _bootstrap(ctx):
    result = _fire_first_turn(_hook(ctx))
    assert isinstance(result, dict) and result.get("context")
    return result["context"]


def _flat(path_or_text):
    text = open(path_or_text, encoding="utf-8").read() if os.path.isfile(path_or_text) else path_or_text
    # Whitespace-normalized so multi-word pins survive markdown line wrapping.
    return " ".join(text.split())


class TestGatesReferenceFile:
    def test_reference_file_exists(self):
        assert os.path.isfile(GATES_PATH)

    def test_reference_names_every_gate(self):
        text = _flat(GATES_PATH)
        for pin in (
            "Red loop",
            "Mutation check",
            "reviewable_files",
            "fresh context",
            "Two-round cap",
        ):
            assert pin in text, f"hermes-gates.md missing gate pin: {pin!r}"

    def test_reference_carries_gate_procedures(self):
        # Name-only stubs must fail here: each phrase is part of an
        # actionable instruction, not a heading.
        text = _flat(GATES_PATH)
        for pin in GATE_SUBSTANCE:
            assert pin in text, f"hermes-gates.md missing procedure pin: {pin!r}"


class TestBootstrapCarriesGates:
    def test_bootstrap_includes_gates_section(self, mock_ctx):
        context = _bootstrap(mock_ctx)
        assert "Code-fix gates (Hermes)" in context

    def test_bootstrap_carries_gate_substance(self, mock_ctx):
        # The section must be the real overlay, not a stub heading: pin one
        # distinctive instruction phrase per gate so gutting the file goes red.
        context = _flat(_bootstrap(mock_ctx))
        for pin in ("Red loop", "Mutation check", "reviewable_files",
                    "fresh context", "Two-round cap") + GATE_SUBSTANCE:
            assert pin in context, f"bootstrap missing gate: {pin!r}"

    def test_gates_section_inside_emphasis_wrapper(self, mock_ctx):
        # The force of the overlay comes from the <EXTREMELY_IMPORTANT>
        # wrapper; a section slid past the closing tag keeps the text but
        # loses the emphasis.
        context = _bootstrap(mock_ctx)
        assert context.index("<EXTREMELY_IMPORTANT>") < context.index(
            "Code-fix gates (Hermes)"
        ) < context.index("</EXTREMELY_IMPORTANT>")


class TestGatesOverlayDegradesGracefully:
    def test_missing_gates_file_keeps_plugin_alive(self, tmp_path):
        # The overlay is fork-local; a partial install (e.g. skills/ re-synced
        # from upstream) must not raise during register() — Hermes silently
        # disables a plugin whose register() throws, which would take the
        # bootstrap and every skill registration down with one missing doc.
        plugin_dir = tmp_path / "plugin"
        shutil.copy(
            os.path.join(REPO, ".hermes-plugin/__init__.py"), plugin_dir.mkdir() or plugin_dir / "__init__.py"
        )
        skills = tmp_path / "skills"
        shutil.copytree(
            os.path.join(REPO, "skills/using-superpowers"),
            skills / "using-superpowers",
        )
        os.remove(skills / "using-superpowers" / "references" / "hermes-gates.md")

        spec = importlib.util.spec_from_file_location(
            "sp_plugin_no_gates_file", str(plugin_dir / "__init__.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        ctx = _mock_ctx()
        module.register(ctx)  # must NOT raise

        result = _fire_first_turn(ctx._hooks["pre_llm_call"])
        assert isinstance(result, dict) and result.get("context")
        assert "Code-fix gates (Hermes)" not in result["context"]
