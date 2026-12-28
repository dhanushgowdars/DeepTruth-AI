# Maintenance roadmap

Limited stabilisation of the existing project. No training, no new datasets, no new models, no redesign.

Status: `[ ]` open, `[x]` done, `[-]` deferred.

## Final milestone: restore recovered models

The original model backup was recovered. This is the last planned maintenance milestone.

Image
- [ ] Verify real inference in the current service with the recovered Xception SavedModel
- [ ] State the observed limits, including the missed manipulated video frames

Audio
- [ ] Load the recovered Wav2Vec2 model with its saved feature extractor
- [ ] Verify the label order against configuration and labelled clips
- [ ] Bound audio duration, validate uploads, fail safely
- [ ] Return model predictions separately from signal measurements
- [ ] Record the two missed OpenAI text-to-speech samples

Video
- [ ] Keep the unavailable state and record why recovery failed

Distribution and verification
- [ ] Frontend changes needed for image and audio results only
- [ ] Model directory layout, install steps and SHA-256 checksums; no weights in Git
- [ ] Mocked regression tests in CI, real-model smoke tests kept separate

Out of scope: retraining, fine-tuning, new datasets, CNN fusion, video architecture or
threshold work, redesign, paid services.

## Earlier milestone: stabilisation (merged)

## Correctness
- [x] Image: a failed inference returns an error, never a "fake" verdict
- [x] Image: remove the unreachable "Grad-CAM" path, label the edge map for what it is
- [x] Audio: no verdict or probability without a model; keep the signal analysis
- [x] Video: start without weights and report unavailable; safe upload handling
- [x] Frontend: unavailable and failed states, no invented scores, backend threshold respected

## Reproducibility
- [x] Per-service dependency files that match the imports
- [x] Document model paths and the artefacts to recover

## Repository quality
- [x] Remove confirmed leftovers, extend `.gitignore`
- [x] Rewrite README to match the code

## Verification
- [x] Backend regression tests (mocked models)
- [x] Frontend error-state tests and build
- [x] CI that needs no weights

## Deferred (needs research, weights or training code)
- [-] Audio neural inference (Model A architecture, Wav2Vec2 label mapping)
- [-] Confirming image preprocessing against training
- [-] Re-evaluating any model or publishing metrics
- [-] Authentication, upload retention, streaming upload limits
- [-] Home page upload dialog and "How It Works" button (placeholders)
- [-] Leftover lint warnings, FastAPI `on_event`, Create React App migration

## Notes
- Also found beyond the audit: video sub-scores generated in the browser; missing
  scores rendered as "Real"; video verdict ignoring the backend threshold; video error
  responses leaving the page stuck; client file name used in a server path.
- Removed files (including `routes/image_routes.py` and a sample `analysis.json`)
  remain in history at commit `5ec5047`.
- Verified with test doubles and with the services running without weights. No trained
  model has been loaded or checked.
