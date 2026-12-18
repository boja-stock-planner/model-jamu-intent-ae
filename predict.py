"""Menebak intent dari satu chat."""
from dataclasses import dataclass
from pathlib import Path

import joblib

from preprocessing import Preprocessor

PATH_MODEL = Path(__file__).parent / "model_intent.joblib"
BATAS_KEYAKINAN = 0.70


@dataclass(frozen=True)
class HasilTebakan:
    teks_bersih: str
    intent: str
    keyakinan: float
    peluang_per_intent: dict

    @property
    def yakin(self):
        return self.keyakinan >= BATAS_KEYAKINAN


class PenebakIntent:
    def __init__(self, path_model=PATH_MODEL):
        self.preprocessor = Preprocessor.dari_file()
        self.model = joblib.load(path_model)

    def tebak(self, chat):
        teks_bersih = self.preprocessor.preprocess(chat)
        daftar_peluang = self.model.predict_proba([teks_bersih])[0]
        peluang_per_intent = dict(zip(self.model.classes_, daftar_peluang))
        intent = max(peluang_per_intent, key=peluang_per_intent.get)
        return HasilTebakan(teks_bersih, intent, peluang_per_intent[intent], peluang_per_intent)


if __name__ == "__main__":
    penebak = PenebakIntent()
    hasil = penebak.tebak(input("Chat: "))
    print(f"{hasil.intent} ({hasil.keyakinan:.0%})")
