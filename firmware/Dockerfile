FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git cmake ninja-build build-essential python3 \
    gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi \
    libstdc++-arm-none-eabi-newlib libusb-1.0-0-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*
ARG PICO_SDK_REV=079c6f39023649b154152db30f1d781e884879bc
RUN git init /opt/pico-sdk \
    && git -C /opt/pico-sdk remote add origin https://github.com/raspberrypi/pico-sdk.git \
    && git -C /opt/pico-sdk fetch --depth=1 origin "${PICO_SDK_REV}" \
    && git -C /opt/pico-sdk checkout --detach FETCH_HEAD \
    && git -C /opt/pico-sdk submodule update --init --recursive --depth=1
ENV PICO_SDK_PATH=/opt/pico-sdk
ARG PICOTOOL_REV=6f6458d792b93685a11423b244a585eaa99eafcf
RUN git init /opt/picotool \
    && git -C /opt/picotool remote add origin https://github.com/raspberrypi/picotool.git \
    && git -C /opt/picotool fetch --depth=1 origin "${PICOTOOL_REV}" \
    && git -C /opt/picotool checkout --detach FETCH_HEAD \
    && git -C /opt/picotool submodule update --init --recursive --depth=1 \
    && cmake -S /opt/picotool -B /opt/picotool-build -G Ninja -DPICOTOOL_NO_LIBUSB=OFF -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /opt/picotool-build --parallel 4 \
    && cmake --install /opt/picotool-build \
    && ldd /usr/local/bin/picotool | grep libusb
WORKDIR /workspace
ENTRYPOINT ["/bin/bash", "/workspace/firmware/build-in-container.sh"]
