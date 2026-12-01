# References

## Inverse Dynamics and Game Pipelines

- **Video PreTraining (VPT)**  
  OpenAI, 2022. The clearest reference for the
  "small labeled set -> IDM -> pseudo-label large unlabeled video -> stronger
  model" loop. The public repository includes an IDM demo and contractor-data
  format, not the full training pipeline.  
  <https://github.com/openai/Video-Pre-Training>

- **Pixels to Play (P2P0.1)**  
  Multi-game behavior cloning with unlabeled public videos and IDM-imputed
  actions. Short paper; useful as a recent architecture and evaluation
  reference.  
  <https://arxiv.org/abs/2508.14295>

- **LAPA / latent action pretraining**  
  Relevant when labeled actions are scarce. Learns latent actions from video
  and later aligns them to real actions.  
  <https://arxiv.org/abs/2410.11758>

## Cube Recognition and Reconstruction

- **magic-stew**  
  Browser cube recognition and solve reconstruction. The useful parts are the
  small perception models, PnP fitting, candidate geometry banks, and
  constrained move search. Its rotations are derived from fitted pose changes,
  not directly supervised.  
  <https://github.com/joongpa/magic-stew>

- **deep-cube**  
  Older PyTorch LRCN/CTC project for cube video recognition. Useful for label
  conventions and sequence-model comparison, but not a modern deployment
  reference.  
  <https://github.com/deep-cube/deep-cube>

- **cubing.js**  
  Cube notation, state transitions, and solver utilities for JavaScript.  
  <https://github.com/cubing/cubing.js>

## Runtime

- **ONNX Runtime**  
  Cross-platform inference for exported models. Keep training code
  framework-native and add ONNX export only after the baseline is stable.  
  <https://onnxruntime.ai/>

## Licensing Notes

- Do not copy code from repositories without a clear license.
- Model-weight licenses may differ from source-code licenses.
- Ultralytics YOLO training code is AGPL-3.0 unless a commercial license is
  obtained.
- `cubing` is MPL-2.0 OR GPL-3.0.
- `onnxruntime` is MIT.
- Blender is GPL; generated images may have different terms from the generator
  itself.
- Record the source and license of every dataset and checkpoint.
