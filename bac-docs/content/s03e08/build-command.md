```
west build -b eps_stm32f405 small-node/app -- \
  -DDTC=/usr/bin/dtc \
  -DOVERLAY_CONFIG="eps_node.conf" \
  -DCONFIG_LOG_CMDS=y
```
