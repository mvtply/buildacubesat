# SPDX-License-Identifier: Apache-2.0

FROM python:3.11-slim
COPY --from=fprime requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
WORKDIR /gds
EXPOSE 5000 50000
