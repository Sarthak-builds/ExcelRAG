from excelrag.core.paths import (
    QUESTIONS_FILE,
    QUESTIONS_HELDOUT_FILE,
    QUESTIONS_V2_FILE,
    SYNTH_OUT_DIR,
)
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.runner import write_all

write_all(
    SynthConfig(),
    SYNTH_OUT_DIR,
    QUESTIONS_FILE,
    QUESTIONS_V2_FILE,
    heldout_path=QUESTIONS_HELDOUT_FILE,
)
