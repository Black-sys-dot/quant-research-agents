import tempfile
import unittest
from pathlib import Path

from demo_03_new_agent import idea, made_up_prices
from research_agent.agent import ResearchAgent
from research_agent.config import Config
from research_agent.llm import ScriptedLLM

FAST = Config(llm_wait_seconds=0)
MOMENTUM = idea("Rises follow rises", "return np.sign(df['close'].pct_change())")


class AgentTest(unittest.TestCase):
    """Gives each test its own empty folder with a price file."""
    pattern = 0.3
    seed = 7

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.prices = self.folder / "prices.csv"
        made_up_prices(self.prices, pattern=self.pattern, seed=self.seed)

    def agent(self, answers, config=FAST, **extra):
        agent = ResearchAgent(ScriptedLLM(answers), self.prices, self.folder / "memory.db", config, **extra)
        self.addCleanup(agent.store.close)
        return agent

    def verdicts(self, report):
        return [f["verdict"] for f in report["findings"]]
