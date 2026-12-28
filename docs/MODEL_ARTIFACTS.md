# Model artifacts

No trained weights are in this repository, and no download location exists for
them. The services start without them and report `model_unavailable`.

Do not substitute another model: the results would not be this project's.

## Where to put the files

| Service | Path (inside `deepfake-backend/`) | Needed for |
|---|---|---|
| Image | `image_service/model/SavedModel/` (`saved_model.pb` and `variables/`) | any image verdict |
| Image | `image_service/model/logistic_regression_model.joblib` | optional score fusion |
| Video | `video_service/video_models/deployment_package/temporal_model_script.pt` | any video verdict |

The video service also downloads EfficientNet-B0 ImageNet weights through
`timm` on first start, so that start needs network access.

After copying, restart the service and check `GET /health` shows
`"model_loaded": true`. Then try a few files whose origin you know. Loading is
not proof that preprocessing matches training.

## To recover from your laptop or Kaggle

**Image**
- [ ] The `SavedModel` folder.
- [ ] The fusion `.joblib`, if one was trained. The service builds features in the order
      `[prob_fake, blur, blockiness, edge, metadata_flag_count]`. An older handler
      (`routes/image_routes.py`, before the maintenance commits) used a different
      four-feature order.
- [ ] The training notebook, to confirm:
  - preprocessing: the service uses Xception `preprocess_input` (-1 to 1), while
    `infer_utils.py`, `infer_wrapper.py` and the older handler scale to 0 to 1
  - output meaning: the service reads the output as the probability of **real**
  - the TensorFlow version

**Video**
- [ ] `temporal_model_script.pt`.
- [ ] The training notebook, to confirm:
  - face crop margin (`inference_app.py` uses 10, `local_infer.py` uses 0)
  - whether EfficientNet-B0 was fine-tuned (if so, its weights are needed too)
  - dataset, split, and how the threshold in `deploy_threshold.json` was chosen
  - the PyTorch version

**Audio** (files alone will not enable audio verdicts: inference code is missing)
- [ ] Wav2Vec2 weights (`model.safetensors` or `pytorch_model.bin`) for
      `audio_service/models/model_B_wav2vec_FINAL/`.
- [ ] Which output index means fake. `config.json` has no label names.
- [ ] Model A weights (`best_model_A.pth`), its network definition and its
      spectrogram preprocessing.
- [ ] The fusion model and the inference notebook or script.
- [ ] Dataset names and how training and evaluation data were split.

## Evidence that is in the repository

- `audio_service/models/model_B_wav2vec_FINAL/checkpoint-*/trainer_state.json`
  records 99.92% evaluation accuracy after 3 epochs. The dataset, split and training
  code are not included, so this is **not** a performance claim.
- `video_service/video_models/deployment_package/metrics_and_threshold.json` records
  AUC 0.983 and F1 0.946. The threshold was picked by maximising F1
  (`threshold_sweep.py`); if the reported F1 comes from the same predictions, it is
  optimistic. The dataset is not named.
