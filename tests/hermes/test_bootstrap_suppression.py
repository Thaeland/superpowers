"""The bootstrap must not be injected into automated sessions.

Hermes passes `platform` and `parent_session_id` to pre_llm_call
(agent/turn_context.py::_collect_pre_llm_call_context). Cron jobs run with
platform="cron", delegate_task children with platform="subagent" and a
non-empty parent_session_id. Injecting the ~5KB bootstrap there wastes the
first-turn budget and derails unattended prompts, so the hook must return
None for those sessions while still bootstrapping interactive ones.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../.hermes-plugin")
))


def _hook(ctx):
    plugin = importlib.import_module("__init__") if "__init__" not in sys.modules \
        else importlib.reload(sys.modules["__init__"])
    plugin.register(ctx)
    return ctx._hooks["pre_llm_call"]


def _fire(hook, **kwargs):
    defaults = {
        "session_id": "s1",
        "user_message": "hi",
        "conversation_history": [],
        "is_first_turn": True,
        "model": "test-model",
        "platform": "cli",
        "parent_session_id": "",
    }
    defaults.update(kwargs)
    return hook(**defaults)


class TestSuppression:
    def test_cron_session_skips_bootstrap(self, mock_ctx):
        hook = _hook(mock_ctx)
        assert _fire(hook, platform="cron") is None

    def test_subagent_session_skips_bootstrap(self, mock_ctx):
        hook = _hook(mock_ctx)
        assert _fire(hook, platform="subagent") is None

    def test_child_session_with_parent_skips_bootstrap(self, mock_ctx):
        hook = _hook(mock_ctx)
        assert _fire(hook, platform="cli", parent_session_id="parent-1") is None

    def test_interactive_first_turn_still_bootstraps(self, mock_ctx):
        # Positive control: suppression must not silence normal sessions.
        hook = _hook(mock_ctx)
        result = _fire(hook, platform="cli")
        assert isinstance(result, dict) and result.get("context")

    def test_older_hermes_omitting_parent_session_id_still_bootstraps(self, mock_ctx):
        # Hermes used to invoke pre_llm_call without parent_session_id at all;
        # the hook must tolerate the missing kwarg, not TypeError on it.
        hook = _hook(mock_ctx)
        result = hook(
            session_id="s1",
            user_message="hi",
            conversation_history=[],
            is_first_turn=True,
            model="test-model",
            platform="cli",
        )
        assert isinstance(result, dict) and result.get("context")

    def test_older_hermes_omitting_platform_still_bootstraps(self, mock_ctx):
        # Very old Hermes invoked pre_llm_call without a platform kwarg at all
        # (the hook default is None). A missing platform must count as
        # interactive: an allowlist-style refactor of the suppression check
        # would otherwise silently drop real users' bootstrap with a green
        # suite.
        hook = _hook(mock_ctx)
        result = hook(
            session_id="s1",
            user_message="hi",
            conversation_history=[],
            is_first_turn=True,
            model="test-model",
        )
        assert isinstance(result, dict) and result.get("context")

    def test_non_first_turn_still_returns_none(self, mock_ctx):
        hook = _hook(mock_ctx)
        assert _fire(hook, platform="cli", is_first_turn=False) is None
