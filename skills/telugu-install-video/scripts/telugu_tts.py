import json, os, sys, wave
import numpy as np
from TTS.utils.synthesizer import Synthesizer

base = "/home/claude/tts/te/te"
cfg = json.load(open(f"{base}/fastpitch/config.json"))
cfg["model_args"]["speakers_file"] = f"{base}/fastpitch/speakers.pth"
cfg["speakers_file"] = f"{base}/fastpitch/speakers.pth"
json.dump(cfg, open(f"{base}/fastpitch/config_fixed.json", "w"))

syn = Synthesizer(tts_checkpoint=f"{base}/fastpitch/best_model.pth", tts_config_path=f"{base}/fastpitch/config_fixed.json",
                  tts_speakers_file=f"{base}/fastpitch/speakers.pth",
                  vocoder_checkpoint=f"{base}/hifigan/best_model.pth", vocoder_config=f"{base}/hifigan/config.json", use_cuda=False)
print("speakers:", syn.tts_model.speaker_manager.speaker_names)

def say(text, out, speaker="male"):
    wav = syn.tts(text, speaker_name=speaker)
    syn.save_wav(wav, out)

if __name__ == "__main__":
    if sys.argv[1] == "test":
        say("నమస్కారం. ఈ వీడియోలో మీటర్ ని సైట్ లో ఎలా ఇన్స్టాల్ చేయాలో చూద్దాం.", "test.wav")
    else:
        sys.path.insert(0, "/home/claude/tts")
        from narration_example import NARR
        os.makedirs("lines", exist_ok=True)
        for sc, lines in NARR.items():
            for i, ln in enumerate(lines):
                out = f"lines/{sc}_{i}.wav"
                if not os.path.exists(out):
                    say(ln, out)
                    print(out, flush=True)
