# train

The training job that runs on a free Kaggle GPU. The same `train.py` serves every customer; only the small config differs.

| Path | What it is |
|---|---|
| `train.py` | Measures the untrained base model, fine-tunes Qwen3-0.6B-Base with LoRA in three segments of 8 epochs, measures after each, then exports compressed `.gguf` files (f16, q8_0, q4_k_m, q2_k) |
| `<customer>/kernel-metadata.json` | Kaggle settings for that customer's job: kernel name and the dataset it reads. The folder name matches `customers/<customer>/` |

```sh
tools/kaggle_push.sh data   customers/<customer> <dataset name>
tools/kaggle_push.sh kernel train/<customer>
```

The job writes answers, the LoRA adapter, the `.gguf` files and `result.json` to the Kaggle kernel output. Keep only the Q4_K_M file and put it in [`models/`](../models/README.md).
