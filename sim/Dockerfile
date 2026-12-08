# SPDX-License-Identifier: Apache-2.0
# Basilisk and Skyfield for the mission simulation: docker build -t bac-sim:local sim
FROM python:3.11-slim
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --root-user-action=ignore -r /tmp/requirements.txt
WORKDIR /sim
