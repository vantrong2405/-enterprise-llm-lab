# customers

One folder per company the model is trained for. The folder name is the **customer name** used everywhere else: `models/<customer>/`, `train/<customer>/`, `DATA_DIR=customers/<customer>` in the app.

| Folder | Company |
|---|---|
| `tomosia-vn/` | TOMOSIA VIETNAM (fictional rulebook written for this project, plus public information) |
| `vn-softco/` | VN SoftCo (fictional handbook) |

Each customer folder has the same layout, see its own `README.md`. To add a company, follow [`PLAYBOOK.md`](../PLAYBOOK.md): copy an existing folder, replace its documents and branding, then build, train, measure and deploy.
