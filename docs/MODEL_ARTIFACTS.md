# Model setup

Trained weights are not in this repository and are not distributed: there is no
public download. They are kept by the maintainer in a private backup archive.
Do not publish or redistribute them without permission. Without them the services
start and report the model as unavailable.

Do not substitute another model: the results would not be this project's.

## Models

| Service | Model | Status |
|---|---|---|
| Image | Xception TensorFlow SavedModel | Supported |
| Audio | Wav2Vec2 sequence classifier | Supported |
| Video | Temporal model over sampled frames | Experimental, currently unsupported |

Test results and training records are in [Evaluation notes](EVALUATION.md).

## Directory layout

Paths are relative to `deepfake-backend/`.

```
image_service/model/SavedModel/
    fingerprint.pb
    saved_model.pb
    variables/variables.data-00000-of-00001
    variables/variables.index
audio_service/models/model_B_wav2vec_FINAL/
    config.json                  (in the repository)
    preprocessor_config.json     (in the repository)
    model.safetensors            (from the backup, 378 MB)
```

## Installation

From the backup archive, copy:

| From, inside the archive's `deepfake-backend/` | To, inside this repository's `deepfake-backend/` |
|---|---|
| `image model/SavedModel/` | `image_service/model/SavedModel/` |
| `audio model/model_B_wav2vec_FINAL/model.safetensors` | `audio_service/models/model_B_wav2vec_FINAL/model.safetensors` |

Only the top-level `model.safetensors` is needed. The `checkpoint-*` folders,
`best_model_A.pth` and the video files are not used.

Then check the files, from `deepfake-backend/`:

```bash
sha256sum -c ../docs/model_checksums.sha256
```

On macOS use `shasum -a 256 -c`. On Windows PowerShell compare the output of
`Get-FileHash <file> -Algorithm SHA256` with
[model_checksums.sha256](model_checksums.sha256).

The archive these hashes were taken from is 3,812,813,588 bytes, SHA-256
`bebd56da0d0e6104ad7846f0834b9d2316027f714793848f1da0a8a218123e62`.

Install each service's `requirements.txt`, start it and check that `GET /health`
shows `"model_loaded": true`.

Git ignores the weight files. A Docker build copies the service folder, so an
image built after installing them contains the weights: do not push it to a
public registry.

## Smoke tests with the real models

These are separate from the mocked tests that CI runs, and skip when the weights
are absent. In the image service's environment, with `pytest` and `httpx`:

```bash
pytest model_tests/test_real_image.py -s
```

In the audio service's environment:

```bash
AUDIO_SMOKE_DIR=/path/to/clips pytest model_tests/test_real_audio.py -s
```

`AUDIO_SMOKE_DIR` holds `real/` and `fake/` folders of `.wav` files whose origin
you know. No recordings are included in the repository.

## Model inputs and outputs

**Image**
- Input 299x299 RGB: centre crop, resize, Xception `preprocess_input` (-1 to 1).
- One output, read as the probability of **real**.
- Verified with TensorFlow 2.22.1 on Python 3.10.

**Audio**
- Input: mono 16 kHz, normalised by the saved feature extractor.
- Two outputs: **index 0 is fake, index 1 is real**.
- Verified with `transformers` 4.57.1 and PyTorch 2.14.1 on Python 3.10.
- The service rejects recordings over 30 s and does not classify ones that are silent
  or under 0.5 s. These limits are this service's choice.

**Video**
- No compatible model is available. Do not copy the backup's video model into the
  service folder; see [why](EVALUATION.md#video-model).
