# Maintenance roadmap

Limited stabilisation of the existing project. No training, no new datasets, no new models, no redesign.

Status: `[ ]` open, `[x]` done, `[-]` deferred. The project is complete after the final
milestone; no further work is planned.

## Final milestone: restore recovered models

The original model backup was recovered. This is the last planned maintenance milestone.

Image
- [x] Verify real inference in the current service with the recovered Xception SavedModel
- [x] State the observed limits, including the missed manipulated video frames

Audio
- [x] Load the recovered Wav2Vec2 model with its saved feature extractor
- [x] Verify the label order against configuration and labelled clips
- [x] Bound audio duration, validate uploads, fail safely
- [x] Return model predictions separately from signal measurements
- [x] Record the two missed OpenAI text-to-speech samples

Video
- [x] Keep the unavailable state and record why recovery failed

Distribution and verification
- [x] Frontend changes needed for image and audio results only
- [x] Model directory layout, install steps and SHA-256 checksums; no weights in Git
- [x] Mocked regression tests in CI, real-model smoke tests kept separate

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

## Deferred
- [-] Video detection: the recovered model is unusable and no retraining is planned
- [-] Audio spectrogram CNN and fusion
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
- The stabilisation milestone was verified with test doubles and without weights. The
  final milestone added real-model smoke tests for image and audio; see
  [MODEL_ARTIFACTS.md](MODEL_ARTIFACTS.md). Neither is an accuracy evaluation.
