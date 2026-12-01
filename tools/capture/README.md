# Cube-IDM capture

Small browser tool that records a solve video and a GAN smart-cube event stream
on one clock.

## Requirements

- Chrome or Edge with Web Bluetooth enabled.
- Node 22 or newer.
- A GAN Gen2/Gen3/Gen4 smart cube. The library also supports some MoYu cubes
  that speak the GAN Gen2 protocol.

## Run

```sh
cd tools/capture
npm install
npm run dev
```

Open the printed `http://127.0.0.1:5173` URL. Camera access requires localhost
or HTTPS.

## Workflow

1. Scramble the cube.
2. Connect the camera and the cube.
3. Fill in the session metadata. Use an anonymous cuber ID.
4. Press **Start capture**. A short 880 Hz beep marks the recording origin.
5. Solve. Stop the capture afterwards.
6. Save both the video and the JSON with the same capture ID.
7. Pass both files to `cube-idm ingest`.

The JSON records host-clock timestamps, cube-clock timestamps, hardware
metadata, facelets, moves, gyro samples (throttled to 20 Hz), and markers. It
does not store the cube MAC address.

