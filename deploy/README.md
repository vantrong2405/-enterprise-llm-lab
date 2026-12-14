# deploy

Scripts and notes to run the chat app and the model on a small Linux server (VPS) with no GPU.

| File | What it does |
|---|---|
| `DEPLOY.md` | Step-by-step guide in Vietnamese, with measured memory and speed on a 2 GB server |
| `setup-vps.sh` | One-time server setup: swap, Node, Ollama, the model, a systemd service |
| `push-app.sh` | Builds the app here and replaces the running copy on the server (keeps the last build as `app.old`) |
| `setup-https.sh` | Adds a domain and HTTPS |
| `llm-app.service` | The systemd unit for the app |
| `Modelfile.template` | Ollama recipe used to load a `.gguf` model; `__GGUF__` is replaced by the file path |

The server does not hold a git checkout. Code reaches it only through `push-app.sh`. The model file comes from the Hugging Face repo, see [`models/README.md`](../models/README.md).
