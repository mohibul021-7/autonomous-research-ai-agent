
import unittest

from research_agent.agent import AutonomousResearchAgent


class TestResearchAgent(unittest.TestCase):

    def setUp(self):
        self.agent = (
            AutonomousResearchAgent.__new__(
                AutonomousResearchAgent
            )
        )

    def test_source_evaluation(self):
        source = {
            "title": "Example Research",
            "url": "https://www.nature.com/example",
            "content": (
                "This is an example research article "
                "with useful information."
            ),
            "score": 0.9
        }

        result = self.agent.evaluate_source(source)

        self.assertIn("quality_score", result)

        self.assertGreaterEqual(
            result["quality_score"], 0
        )

        self.assertLessEqual(
            result["quality_score"], 1
        )

    def test_invalid_empty_topic(self):
        with self.assertRaises(ValueError):
            self.agent.run("")


if __name__ == "__main__":
    unittest.main()
