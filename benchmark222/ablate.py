"""Matched seed and updates. Never write the model being evaluated."""
from recovery import train
from recovery.policy import Policy
import json,numpy as np,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PilotOnly:
    def glob(self,_):
        return (ROOT/'datasets/pi221').glob('pilot*.gz')

train.SAVE=ROOT/'results/pi222/no-aggregation'
train.SAVE.mkdir()
train.DATA=PilotOnly()
train.train('goal',7,0)
