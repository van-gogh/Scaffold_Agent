"""Tests for code_debug Pydantic schemas."""
from small_agent.skills.code_debug.schemas import (
    ParsedError, RepoMap, RetrievedContext,
    DebugHypothesis, DebugHypotheses, HypothesisInspection,
    PatchProposal, FinalDebugReport,
)


class TestParsedError:
    def test_valid(self):
        pe = ParsedError(error_type="TypeError", error_message="bad arg",
                         stack_trace=["line 1", "line 2"],
                         suspect_files=["main.py"], suspect_symbols=["add"],
                         confidence=0.9)
        assert pe.error_type == "TypeError"
        assert len(pe.stack_trace) == 2
        assert pe.confidence == 0.9

    def test_defaults(self):
        pe = ParsedError(error_type="ValueError", error_message="oops",
                         stack_trace=[], suspect_files=[], suspect_symbols=[])
        assert pe.confidence == 0.5  # default


class TestRepoMap:
    def test_valid(self):
        rm = RepoMap(root="/repo", languages=["Python"], frameworks=["none"],
                     important_files=[], source_files=["main.py"],
                     test_files=[], config_files=[], notes="small project")
        assert rm.root == "/repo"


class TestDebugHypotheses:
    def test_list_of_2(self):
        dh = DebugHypotheses(hypotheses=[
            DebugHypothesis(title="root cause A", explanation="...", evidence_ids=[],
                            suspect_files=[], confidence=0.8, next_actions=[]),
            DebugHypothesis(title="root cause B", explanation="...", evidence_ids=[],
                            suspect_files=[], confidence=0.3, next_actions=[]),
        ])
        assert len(dh.hypotheses) == 2
        assert dh.hypotheses[0].confidence > dh.hypotheses[1].confidence


class TestHypothesisInspection:
    def test_risk_levels(self):
        for level in ["low", "medium", "high"]:
            hi = HypothesisInspection(hypothesis_title="x", enough_evidence=True,
                                       required_files=[], patch_strategy="simple",
                                       risk_level=level, reason="ok")
            assert hi.risk_level == level


class TestPatchProposal:
    def test_valid(self):
        pp = PatchProposal(summary="fix arg count", rationale="add(1) -> add(1,2)",
                           files_changed=["main.py"], unified_diff="--- a\n+++ b\n@@ -1 +1 @@",
                           risk_level="low", verification_command="python main.py")
        assert "---" in pp.unified_diff


class TestFinalDebugReport:
    def test_valid(self):
        fdr = FinalDebugReport(root_cause="missing arg", changed_files=["main.py"],
                               patch_summary="added default", verification_command="python main.py",
                               verification_passed=True, verification_output_summary="ok",
                               remaining_risks=[], next_steps=[])
        assert fdr.verification_passed is True
