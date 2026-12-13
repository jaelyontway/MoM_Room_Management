# Square booking sync

This optional integration blocks time for a second therapist when a couples appointment is booked. It can write to the configured Square account and runs separately from the Dashboard.

Run commands from the repository root with the shared Square configuration. Webhook mode also requires Flask (`python -m pip install Flask`).

- Webhook mode: `python main.py`
- Polling mode: `python polling_mode.py`

The root commands forward to the implementations in this directory. See the [setup guide](QUICK_START.md) or [中文使用指南](使用指南.md).
