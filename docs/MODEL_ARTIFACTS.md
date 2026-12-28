# Model artifacts

Trained weights are not in this repository and are not distributed: there is no
public download. They are kept by the maintainer in a private backup archive.
Do not publish or redistribute them without permission. Without them the services
start and report the model as unavailable.

Do not substitute another model: the results would not be this project's.

## Status

| Service | Model | Status |
|---|---|---|
| Image | Xception TensorFlow SavedModel | Restored. Real inference verified |
| Audio | Wav2Vec2 sequence classifier | Restored. Real inference verified |
| Video | EfficientNet-B3 + BiLSTM TorchScript | **Not restored.** Unusable, see below |

"Verified" means the model loads and behaves as described on a handful of
samples. It is not an accuracy measurement.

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

## Image model

- Input 299x299 RGB: centre crop, resize, Xception `preprocess_input` (-1 to 1).
- One output, read as the probability of **real**.
- Verified with TensorFlow 2.22.1 on Python 3.10.
- No score-fusion file was recovered, so the network's score is used alone.

Observed:

| Input | Probability of fake |
|---|---|
| `samples/test.jpg`, a StyleGAN2 synthetic face | 0.987 |
| One frame from each of 10 real videos | all below 0.04 |
| One frame from each of 10 manipulated videos | all below 0.04: **all missed** |

Treat it as an image classifier that does not detect the manipulations in those
videos. It is not a general deepfake detector. The training notebook and dataset
for this model have not been identified.

## Audio model

- Input: mono 16 kHz, normalised by the saved feature extractor.
- Two outputs: **index 0 is fake, index 1 is real**. `config.json` has no label
  names; the order was established with recordings of known origin.
- Verified with `transformers` 4.57.1 and PyTorch 2.14.1 on Python 3.10.
- The service rejects recordings over 30 s and does not classify ones that are
  silent or under 0.5 s. These limits are this service's choice; the training
  clip length is not known.

Initial smoke test, eight clips:

| Clips | Predicted correctly |
|---|---|
| 4 real speech | 4 of 4 |
| 2 FlashSpeech synthetic | 2 of 2 |
| 2 OpenAI text-to-speech | **0 of 2**, both labelled real with high scores |

Eight clips say nothing reliable about accuracy, and some may resemble the
training data. Scores are not calibrated. No CNN or fusion model is used.

The `trainer_state.json` files in the repository record 99.92% evaluation
accuracy. The dataset split and training code are not available, and the OpenAI
result shows it should not be read as performance on new material.

## Video model: recovery unsuccessful

The video service reports `model_unavailable` and is meant to stay that way.

- The recovered `temporal_model_script.pt` is EfficientNet-B3 + BiLSTM over whole
  frames with two outputs. The service was written for EfficientNet-B0 face
  embeddings and one output, so the two do not fit.
- Run directly on the 10 real and 30 manipulated videos packaged with it, it
  called **every video real** under each input variant tried.
- The packaged `metrics_and_threshold.json` (AUC 0.983, threshold 0.347) could not
  be reproduced with it.

**Do not copy that file into the service folder.** The file would load, the
service would report a model, and every prediction would then fail.

## Not recovered

The image training notebook, a score-fusion file, a working video model, the
audio spectrogram CNN's preprocessing, dataset splits and evaluation code.
