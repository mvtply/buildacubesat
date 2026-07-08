# Rocinante Security Considerations

## Command Authentication (PoC baseline)
1. AES-CMAC tag on every command frame
2. Monotonic sequence number (rejects replayed commands)
3. Pre-shared key loaded onto hardware at integration (never in the public source)

## To be defined beyond PoC
- Key provisioning workflow: How does the key get onto the hardware?
- Sequence number recovery: What happens if it's lost after a power anomaly?
- Acceptance window tuning: How much sequence drift do we tolerate before requiring recovery?
- Internal bus authentication: CSP traffic between nodes or uplink only? (Currently: uplink only)