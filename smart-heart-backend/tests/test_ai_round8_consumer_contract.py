import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_SAFETY = (
    PROJECT_ROOT / "smartheart-dashboard" / "src" / "components" / "SafetyAuditView.jsx"
)
DASHBOARD_SESSION = (
    PROJECT_ROOT / "smartheart-dashboard" / "src" / "pages" / "SessionDetail.jsx"
)
APP_MODEL = (
    PROJECT_ROOT
    / "SmartHeart-Care-App"
    / "lib"
    / "features"
    / "ecg"
    / "data"
    / "models"
    / "ai_analysis_response.dart"
)
APP_RESULT = (
    PROJECT_ROOT
    / "SmartHeart-Care-App"
    / "lib"
    / "features"
    / "ecg"
    / "presentation"
    / "screens"
    / "result_screen.dart"
)


class AiRound8ConsumerContractTest(unittest.TestCase):
    def test_dashboard_uses_exactly_four_structured_safety_gates(self):
        source = DASHBOARD_SAFETY.read_text(encoding="utf-8")
        for gate in ("flatline", "mobile_sqi", "beats_count", "stability"):
            self.assertIn(f"id: '{gate}'", source)
        self.assertEqual(source.count("{ id: '"), 4)
        self.assertIn("pipelineStatus.failed_safety_gates", source)
        self.assertNotIn("AI Uncertainty Score", source)
        self.assertNotIn("< 0.65", source)

    def test_dashboard_refused_state_keeps_graph_and_suppresses_result(self):
        source = DASHBOARD_SESSION.read_text(encoding="utf-8")
        self.assertIn("decision?.result_valid === false", source)
        self.assertIn("AI RESULT REFUSED", source)
        self.assertIn("No valid primary label", source)
        self.assertIn("ECG Signal Viewer (always shown)", source)
        self.assertIn("!isCaregiver && isRefused && probabilities", source)
        self.assertIn("!isCaregiver && !isRefused", source)

    def test_flutter_parses_decision_and_refused_state(self):
        model = APP_MODEL.read_text(encoding="utf-8")
        result = APP_RESULT.read_text(encoding="utf-8")
        for field in (
            "result_valid",
            "display_primary_label",
            "secondary_probability_thresholds_enabled",
            "multi_label_decision_enabled",
            "probabilities_visibility",
        ):
            self.assertIn(field, model)
        self.assertIn("!summary.resultValid", result)
        self.assertIn("AI Result Unavailable", result)
        self.assertIn("Primary model score", result)


if __name__ == "__main__":
    unittest.main()
