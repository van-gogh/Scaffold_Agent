"""Code Debug domain verifiers."""
from small_agent.core.verifier import VerificationResult, Verifier


class PatchAppliesVerifier(Verifier):
    """Verifies a patch was successfully applied to the repo."""
    name = "patch_applies"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        if not tool_results:
            return VerificationResult(passed=False, reason="No tool results for patch apply")
        patch_result = None
        for tr in tool_results:
            if tr.metadata.get("patch_applied"):
                patch_result = tr
                break
        if patch_result and patch_result.ok:
            return VerificationResult(passed=True, reason="Patch applied successfully")
        return VerificationResult(
            passed=False, reason="Patch did not apply",
            retryable=True,
            feedback="Check patch content matches current file state",
        )


class CommandSuccessVerifier(Verifier):
    """Verifies a shell command returned exit code 0."""
    name = "command_success"

    def verify(self, task, step, state, model_output, tool_results, output_schema=None):
        for tr in tool_results:
            if isinstance(tr.data, dict) and "return_code" in tr.data:
                rc = tr.data["return_code"]
                if rc == 0:
                    return VerificationResult(passed=True, reason="Command succeeded")
                return VerificationResult(passed=False,
                    reason=f"Command failed with exit code {rc}",
                    retryable=True, feedback=tr.data.get("stderr", ""))
        return VerificationResult(passed=False, reason="No shell command result found")
