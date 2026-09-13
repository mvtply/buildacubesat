# Ground

`fprime-gds` for the `BacSbc` deployment, over TCP on the lab network. The flight link is tracked in [BAC-SBC-TN-002](../large-node/docs/BAC-SBC-TN-002.md).

## Dictionary

The GDS decodes with the dictionary of the deployment build:

```
large-node/fprime/build-artifacts/<platform>/BacSbc/dict/BacSbcTopologyDictionary.json
```

## Option A: container

Needs Docker Compose 2.17 or newer.

```bash
cd ground/gds
docker compose up -d
docker compose down
```

The dictionary is mounted from the aarch64 build of this checkout. For another build, set `BAC_DICT_DIR` to the directory that holds `BacSbcTopologyDictionary.json`.

| Port or path | Use |
|---|---|
| `5000` | Web GUI |
| `50000` | `bac-sbc -a <host> -p 50000` connects here |
| `ground/gds/files/` | Downlinked and uplinked files |
| `ground/gds/logs/` | Session logs |

## Option B: virtual environment

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r large-node/fprime/lib/fprime/requirements.txt
fprime-gds --no-app --gui-addr 0.0.0.0 \
    --dictionary <dict-dir>/BacSbcTopologyDictionary.json \
    --file-storage-directory ./files \
    --logs ./logs
```

## Receiving an image

1. `camCapture.CAPTURE camId=Primary`. `CAPTURE_COMPLETE` reports the path and size, `CAPTURE_FAIL` the reason.
2. Downlink the preview named by `THUMBNAIL_READY`, then the full frame if it is worth the pass:

   ```
   fileDownlink.SendFile sourceFileName=/data/images/latest_thumb.jpg destFileName=latest_thumb.jpg
   fileDownlink.SendFile sourceFileName=/data/images/latest.jpg destFileName=latest.jpg
   ```

   `fileDownlink.SendPartial` sends a byte range, for example `startOffset=0 length=16384`.
3. The file lands in `ground/gds/files/`.

`latest.jpg` and `latest_thumb.jpg` always hold the newest capture.

`camCapture.SET_AUTO_CAPTURE periodTicks=N` captures every N ticks of the 0.25 Hz rate group, so N=15 is one image per minute. Zero disables it, and it is zero after every reboot. `camCapture.SET_CAMERA` selects the camera for automatic captures.

`systemd-tmpfiles` deletes images older than 30 days, and a capture is refused with `STORAGE_LOW` when `/data` falls below the reserve. The `storageFreeKiB` channel reports the free space.

## Commands without the GUI

The GDS REST endpoint sends a command to the connected deployment. Neither it nor the GUI authenticates, and `--gui-addr 0.0.0.0` binds both to every interface, so anyone who reaches port 5000 can command the deployment: keep it on an isolated bench, or bind to `127.0.0.1` and reach it through an SSH tunnel.

```bash
curl -X PUT http://<host>:5000/commands/camCapture.CAPTURE \
    -H 'Content-Type: application/json' \
    -d '{"key": "0xfeedcafe", "arguments": ["Primary"]}'
```
