"""Matched base/adapted evaluation using the app decoder and chrF++.

This module generates fresh predictions; cache decisions belong to the runner.
"""
KAM, ENG = "kam_Latn", "eng_Latn"


def translate(model, tok, sentences, src, tgt, device, batch=16):
    from app.translate import nllb_generate

    out = []
    for i in range(0, len(sentences), batch):
        out += nllb_generate(model, tok, sentences[i:i + batch], src, tgt, device=device)
    return out


def evaluate(model, tok, tests, label, device, log=print):
    from sacrebleu.metrics import CHRF

    model.eval()
    scores, outputs = {}, {}
    for name, pairs in tests.items():
        kam, eng = [p[0] for p in pairs], [p[1] for p in pairs]
        for direction, src, refs, sl, tl in (("kam_to_en", kam, eng, KAM, ENG), ("en_to_kam", eng, kam, ENG, KAM)):
            hyps = translate(model, tok, src, sl, tl, device=device)
            scores[f"{name}/{direction}"] = round(CHRF(word_order=2).corpus_score(hyps, [refs]).score, 2)
            outputs[f"{name}/{direction}"] = hyps
            log(f"[{label}] {name} {direction}: chrF++ {scores[f'{name}/{direction}']}")
    return scores, outputs
