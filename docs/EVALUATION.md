# Evaluation notes

What has been tested, what the training records say and where the known gaps are.
Nothing here is a benchmark: the sample sets are very small, scores are not calibrated,
and the dataset splits and evaluation code are not available.

- [Image model](#image-model)
- [Audio model](#audio-model)
- [Video model](#video-model)
- [Other limitations](#other-limitations)
- [Earlier defects and their fixes](#earlier-defects-and-their-fixes)

## Image model

| Input | Probability of fake |
|---|---|
| `image_service/samples/test.jpg`, a StyleGAN2 synthetic face | 0.987 |
| One frame from each of 10 real videos | all below 0.04 |
| One frame from each of 10 manipulated videos | all below 0.04: **all missed** |

The classifier did not detect the manipulations in those videos, so it should not be
treated as a general deepfake detector. Its training notebook and dataset have not been
identified, so preprocessing has not been checked against training. No score-fusion
file was recovered; the network's score is used alone.

## Audio model

Initial smoke test, eight clips:

| Clips | Predicted correctly |
|---|---|
| 4 real speech | 4 of 4 |
| 2 FlashSpeech synthetic | 2 of 2 |
| 2 OpenAI text-to-speech | **0 of 2**, both labelled real with high scores |

Some clips may resemble the training data. `config.json` stores no label names; the
output order (0 = fake, 1 = real) was established with these recordings.

### Training record

From `trainer_state.json` in
`audio_service/models/model_B_wav2vec_FINAL/checkpoint-954/`:
3 epochs, 954 steps, batch size 16.

| Epoch | Evaluation loss | Evaluation accuracy |
|---|---|---|
| 1 | 0.0124 | 99.80% |
| 2 | 0.0180 | 99.67% |
| 3 | 0.0058 | 99.92% |

These are the figures logged during training. The dataset split and training code are
not available to reproduce them, and the text-to-speech result above shows they should
not be read as performance on new material.

A spectrogram CNN and a fusion step were planned. They are not part of the application,
because the CNN's preprocessing and label order could not be confirmed.

## Video model

Video detection is experimental and currently unsupported. The service reports
`model_unavailable`.

- The recovered `temporal_model_script.pt` is EfficientNet-B3 + BiLSTM with attention
  over whole frames, with two outputs. The service was written for EfficientNet-B0 face
  embeddings and one output, so the two do not fit.
- Run directly on the 10 real and 30 manipulated videos packaged with it, it called
  **every video real** under each input variant tried.
- The recorded metrics in
  [`metrics_and_threshold.json`](../deepfake-backend/video_service/video_models/deployment_package/metrics_and_threshold.json)
  (AUC 0.983, F1 0.946, threshold 0.347) could not be reproduced with it.

**Do not copy that model file into the service folder.** It would load, the service
would report a model, and every prediction would then fail.

## Other limitations

- No authentication. Image and audio uploads are stored on the server and served by
  their generated names until deleted by hand. Do not expose the services publicly.
- Upload size is checked after the request has been received; use a proxy limit if exposed.
- The frontend is built with Create React App, which is no longer maintained.
- The home page's upload dialog and "How It Works" button are placeholders.
- Some general marketing text in the interface has not been verified by measurement.

## Earlier defects and their fixes

The initial public release had problems that were corrected later. They are recorded
here for transparency; the current application does not have them.

| Earlier behaviour | Now |
|---|---|
| A failed image inference could return a "fake" verdict | Returns an error |
| An edge map was labelled as a Grad-CAM heatmap | Labelled as an edge map |
| Audio showed verdicts and scores with no model connected | A verdict only when the model ran |
| Video sub-scores were generated in the browser | Only backend results are shown |
| Missing scores were displayed as "Real" | Shown as no verdict |

Screenshots from that release are in [`screenshots/archive/`](screenshots/archive/).
