# Maintenance roadmap

Limited stabilisation of the existing project. No training, no new datasets, no new models, no redesign.

Status: `[ ]` open, `[x]` done, `[-]` deferred.

## Correctness
- [ ] Image: a failed inference returns an error, never a "fake" verdict
- [ ] Image: remove the unreachable "Grad-CAM" path, label the edge map for what it is
- [ ] Audio: no verdict or probability without a model; keep the signal analysis
- [ ] Video: start without weights and report unavailable; safe upload handling
- [ ] Frontend: unavailable and failed states, no invented scores, backend threshold respected

## Reproducibility
- [ ] Per-service dependency files that match the imports
- [ ] Document model paths and the artefacts to recover

## Repository quality
- [ ] Remove confirmed leftovers, extend `.gitignore`
- [ ] Rewrite README to match the code

## Verification
- [ ] Backend regression tests (mocked models)
- [ ] Frontend error-state tests and build
- [ ] CI that needs no weights

## Deferred (needs research, weights or training code)
- [-] Audio neural inference (Model A architecture, Wav2Vec2 label mapping)
- [-] Confirming image preprocessing against training
- [-] Re-evaluating any model or publishing metrics
