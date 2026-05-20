# messenger-forwarder

Forward messages between chats using a userbot session. Currently ships with a Telegram adapter; new messengers plug in by implementing `MessengerAdapter`.

Messages are re-sent as if they originated from the running account — no "Forwarded from" header, no source/sender prefix. Same-platform routes preserve text, media, and formatting; cross-platform routes carry only the text body.

## Requirements

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) for dependency management
- A Telegram account and API credentials from <https://my.telegram.org> → *API development tools*

## Setup

1. Install dependencies:

   ```sh
   uv sync
   ```

2. Copy the example configs and fill them in:

   ```sh
   cp .env.example .env
   cp config.example.toml config.toml
   ```

   Put your `TELEGRAM_API_ID` / `TELEGRAM_API_HASH` in `.env`.

3. Log in interactively. This creates `data/telegram.session`, which contains your account credentials — keep it secret and never commit it.

   ```sh
   uv run python auth.py
   ```

4. List your chats to find the IDs you want to route between:

   ```sh
   uv run python list_chats.py
   ```

5. Edit `config.toml` to add one `[[routes]]` block per source → sink pair. Fan-out is just multiple routes with the same source.

6. Run the forwarder:

   ```sh
   uv run python main.py
   ```

## Configuration

`config.toml`:

```toml
log_level = "INFO"

[[routes]]
source_platform = "telegram"
source_chat = -1001234567890   # negative int for groups/channels, or "@public_handle"
sink_platform = "telegram"
sink_chat = -1009876543210
```

`.env`:

| Variable            | Purpose                                                       |
| ------------------- | ------------------------------------------------------------- |
| `TELEGRAM_API_ID`   | From my.telegram.org                                          |
| `TELEGRAM_API_HASH` | From my.telegram.org                                          |
| `TELEGRAM_SESSION`  | Session file path without extension (default `data/telegram`) |
| `CONFIG_FILE`       | Path to the TOML config (default `config.toml`)               |

## Deployment

The session file is portable — run `auth.py` once locally, then copy `data/telegram.session` to the deployment target along with `.env` and `config.toml`.

### Docker

The Dockerfile builds a Python 3.12-slim image with dependencies resolved by `uv`. Secrets and runtime config (`.env`, `config.toml`, `data/`) are **not** baked into the image — they are mounted at runtime via `compose.yaml`.

> Substitute `<dockerhub-user>` with your Docker Hub username. Substitute `<user>@<host>` with your server SSH target. The examples assume an ARM64 server (e.g. Oracle Ampere, AWS Graviton). For x86_64 servers, swap `linux/arm64` → `linux/amd64`.

Check the server architecture if unsure:

```sh
ssh <user>@<host> uname -m     # x86_64 → amd64,  aarch64 → arm64
```

#### Step 1 — Docker Hub login + buildx (local, one-time)

```sh
docker login
docker buildx create --name forwarder --use
```

#### Step 2 — Build & push the image (local)

```sh
docker buildx build \
  --platform linux/arm64 \
  --tag <dockerhub-user>/messenger-forwarder:latest \
  --push .
```

First build pulls the ARM64 base image and resolves dependencies — expect 2–5 minutes.

#### Step 3 — Upload runtime files to the server (local → server)

Only four files go to the server. The image is pulled separately from Docker Hub, and source code stays out.

```sh
ssh <user>@<host> "mkdir -p ~/messenger-forwarder/data"

scp compose.yaml .env config.toml <user>@<host>:~/messenger-forwarder/
scp data/telegram.session       <user>@<host>:~/messenger-forwarder/data/
```

The session file is portable — no need to re-run `auth.py` on the server.

The container runs as UID 1000 and writes a SQLite journal alongside the session file, so `data/` must be writable by UID 1000 on the host. On hosts where the default login user is not UID 1000 (e.g. `opc` is UID 1000 on Oracle Cloud images while `ubuntu` is not), run this once after uploading:

```sh
ssh <user>@<host> "sudo chown -R 1000:1000 ~/messenger-forwarder/data"
```

If you see `sqlite3.OperationalError: attempt to write a readonly database` in the logs, this is the cause.

#### Step 4 — Configure and start (on the server)

SSH in, point `compose.yaml` at your pushed image, then bring up the stack:

```sh
ssh <user>@<host>
cd ~/messenger-forwarder

# Edit compose.yaml and set:
#   image: docker.io/<dockerhub-user>/messenger-forwarder:latest

docker compose pull
docker compose up -d
docker compose logs -f
```

A log line like `telegram connected as ... (@...)` confirms it's running.

#### Step 5 — Update flow

After pushing a new image from your dev machine:

```sh
# Local
docker buildx build --platform linux/arm64 \
  --tag <dockerhub-user>/messenger-forwarder:latest --push .

# Server
ssh <user>@<host> 'cd ~/messenger-forwarder && docker compose pull && docker compose up -d'
```


## Architecture

```
messenger_forwarder/
├── core/
│   ├── adapter.py    # MessengerAdapter ABC: run / on_message / send
│   ├── message.py    # Normalized Message dataclass (keeps platform-native raw)
│   ├── config.py     # TOML loader → Route list
│   └── router.py     # Indexes routes, fans out per incoming message
└── adapters/
    └── telegram.py   # Telethon-backed adapter
```

`main.py` builds only the adapters required by the configured routes, wires the router as the message callback on each, and runs them concurrently.

### Adding a new platform

1. Create `messenger_forwarder/adapters/<platform>.py` with a class that extends `MessengerAdapter` and sets `platform = "<platform>"`.
2. Implement `run`, `on_message`, and `send`.
3. Register it in `_build_adapters` in `main.py`, sourcing credentials from environment variables.
