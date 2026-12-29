import pandas as pd
import numpy as np
import json
class QuantResearchAgent:
    def __init__(self, llm, data_path):
        self.llm = llm
        self.data = pd.read_csv(data_path)
        self.memory = []
        self.best_score = 0
    def generate_hypothesis(self):
        prompt = f"""
        Previous research:
        {self.memory}
        Dataset:
        {self.data.head(100).to_string()}
        Generate a profitable trading hypothesis
        and return executable Python code.
        """
        return self.llm.generate(prompt)
    def execute_hypothesis(self, code):
        namespace = {"df": self.data}
        exec(code, namespace)
        return namespace["signal"]
    def evaluate_strategy(self, signal):
        returns = self.data["close"].pct_change()
        strategy_returns = signal * returns
        sharpe = (
            strategy_returns.mean()
            / strategy_returns.std()
        ) * np.sqrt(252)
        return sharpe
    def research(self):
        while True:
            code = self.generate_hypothesis()
            signal = self.execute_hypothesis(code)
            score = self.evaluate_strategy(signal)
            if score > self.best_score:
                   self.best_score = score
                   self.memory.append({
                       "code": code,
                       "sharpe": score
                   })
                   with open("memory.json", "w") as f:
                       json.dump(self.memory, f)
            if score > 3:
                 return {
                      "status": "VERIFIED",
                      "sharpe": score,
                      "strategy": code
                 }
