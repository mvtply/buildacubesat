```mermaid
flowchart LR
    Cam["CamCapture<br/><small>captures image</small>"]
    DP["DataProducts<br/><small>temporary storage</small>"]
    FD["FileDownlink<br/><small>sends when link is available</small>"]

    Cam -->|"ImageBuffer<br/>typed port"| DP
    DP -->|"BufferRef<br/>typed port"| FD
```